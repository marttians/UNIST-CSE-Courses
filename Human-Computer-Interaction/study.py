"""Reproducible study cases, trial progress, scoring, and CSV export."""

import csv
import random
import re
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
from uuid import uuid4


GRID_COLS, GRID_ROWS = 8, 5
CORRECTION_SIZE = 12
NEAR_DEPTH, FAR_DEPTH = 2, 8
PARTICIPANT_ID = re.compile(r"[A-Za-z0-9_-]{1,24}")
GRID_NEIGHBORS = ((-1, 0), (1, 0), (0, -1), (0, 1))
WORKLOAD_QUESTIONS = (
    ("mental_demand", "Mental demand", "How mentally demanding was the task?"),
    ("physical_demand", "Physical demand", "How physically demanding was the task?"),
    ("frustration", "Frustration", "How frustrated did you feel during the task?"),
)


class Method(Enum):
    CTRL_CLICK = "Ctrl+Click"
    MARQUEE = "Rectangular Marquee"
    PATH = "Continuous Path Selection"


class Task(Enum):
    MULTI_OBJECT = "Task 1: Multi-object Selection"
    CORRECTION = "Task 2: Traceback Correction"


@dataclass(frozen=True)
class TrialCase:
    task: Task
    number: int
    condition: str
    seed: int
    targets: frozenset[int]
    initial_history: tuple[int, ...] = ()
    incorrect_id: int | None = None
    depth: int | None = None

    @property
    def trial_id(self):
        task_number = 1 if self.task == Task.MULTI_OBJECT else 2
        return f"T{task_number}-{self.number:02d}"

    def layout(self):
        layout = {
            "target_ids": sorted(self.targets),
            "initial_history": list(self.initial_history),
            "incorrect_id": self.incorrect_id,
            "traceback_depth": self.depth,
        }
        if self.task == Task.MULTI_OBJECT:
            layout.update(layout_metrics(self.targets))
        return layout


def layout_metrics(target_ids):
    cells = {divmod(oid, GRID_COLS) for oid in target_ids}
    nearest = [min(abs(row - r) + abs(col - c) for r, c in cells - {(row, col)})
               for row, col in cells] if len(cells) > 1 else []
    neighbors = [(row + dr, col + dc) for row, col in cells for dr, dc in GRID_NEIGHBORS
                 if 0 <= row + dr < GRID_ROWS and 0 <= col + dc < GRID_COLS]
    return {
        "mean_nearest_target_grid_steps": mean(nearest) if nearest else None,
        "adjacent_distractor_ratio": (sum(cell not in cells for cell in neighbors) / len(neighbors)
                                      if neighbors else None),
    }


def scattered_targets(seed, count):
    """Sample a fixed layout spanning all rows and both sides of the grid."""
    rng = random.Random(seed)
    cells = [(row, col) for row in range(GRID_ROWS) for col in range(GRID_COLS)]
    while True:
        sample = set(rng.sample(cells, count))
        rows, cols = zip(*sample)
        if len(set(rows)) != GRID_ROWS or min(cols) > 1 or max(cols) < GRID_COLS - 2:
            continue
        isolated = sum(
            not any((row + dr, col + dc) in sample
                    for dr, dc in GRID_NEIGHBORS)
            for row, col in sample
        )
        if isolated >= 2:
            return frozenset(row * GRID_COLS + col for row, col in sample)


def build_cases(near_depth=NEAR_DEPTH, far_depth=FAR_DEPTH):
    if not 1 <= near_depth < far_depth <= CORRECTION_SIZE:
        raise ValueError(f"Depths must satisfy 1 <= near < far <= {CORRECTION_SIZE}.")

    selection_cases = tuple(
        TrialCase(Task.MULTI_OBJECT, number, "distributed", seed,
                  scattered_targets(seed, count))
        for number, (seed, count) in enumerate(
            ((701, 8), (702, 12), (703, 10), (704, 15),
             (705, 11), (706, 14), (707, 9), (708, 13)), start=1
        )
    )
    correction_cases = []
    for seed in (721, 722):
        incorrect_id, *correct_order = random.Random(seed).sample(
            range(GRID_COLS * GRID_ROWS), CORRECTION_SIZE
        )
        for condition, depth in (("near", near_depth), ("far", far_depth)):
            index = CORRECTION_SIZE - depth
            history = (*correct_order[:index], incorrect_id, *correct_order[index:])
            correction_cases.append(TrialCase(
                Task.CORRECTION, len(correction_cases) + 1, condition, seed,
                frozenset(correct_order), history, incorrect_id, depth,
            ))
    return {Task.MULTI_OBJECT: selection_cases, Task.CORRECTION: tuple(correction_cases)}


def selection_metrics(selected, targets):
    tp = len(selected & targets)
    fp = len(selected - targets)
    fn = len(targets - selected)
    union = tp + fp + fn
    return {
        "target_count": len(targets), "tp": tp, "fp": fp, "fn": fn, "error_count": fp + fn,
        "accuracy": tp / union if union else 1.0,
        "miss_rate": fn / len(targets) if targets else 0.0,
        "error_rate": (fp + fn) / len(targets) if targets else 0.0,
    }


CONTEXT_FIELDS = ("session_id", "participant_id", "method", "task", "trial_id",
                  "trial_number", "condition", "seed")
LAYOUT_FIELDS = ("target_ids", "initial_history", "incorrect_id", "traceback_depth",
                 "mean_nearest_target_grid_steps", "adjacent_distractor_ratio")
TRIAL_FIELDS = (*CONTEXT_FIELDS, *LAYOUT_FIELDS, "selected_ids", "prompt_t_s", "submitted_t_s",
                "time_to_submit_s", "completion_time_s", "target_count", "tp", "fp", "fn",
                "error_count", "accuracy", "miss_rate", "error_rate", "correct_selection_t_s",
                "correction_time_s", "correction_success", "correction_actions",
                "remaining_incorrect_count", "remaining_incorrect_ids",
                "accidentally_deselected_count", "accidentally_deselected_ids")
EVENT_FIELDS = ("t", "event", *CONTEXT_FIELDS, *LAYOUT_FIELDS, "prompt_t_s", "submitted_t_s",
                "correct_selection_t_s", "obj", "action",
                "session", "mode", "index", "steps", "pos", "selected_ids")
RATING_FIELDS = ("session_id", "participant_id", "method", "task", "rated_at_t_s",
                 *(field for field, _, _ in WORKLOAD_QUESTIONS))


def valid_workload_score(score):
    return 0 <= score <= 100 and score % 5 == 0


@dataclass
class ActiveTrial:
    case: TrialCase
    started_at: float | None = None
    correction_actions: int = 0
    correct_at: float | None = None


class Study:
    def __init__(self, participant_id="", near_depth=NEAR_DEPTH, far_depth=FAR_DEPTH):
        self.case_plan = build_cases(near_depth, far_depth)
        self.participant_id = participant_id
        self.session_id = uuid4().hex
        self.method = Method.PATH
        self.task = Task.MULTI_OBJECT
        self.case_offset = 0
        self.active = None
        self.results = {}
        self.ratings = {}

    @property
    def block(self):
        return self.participant_id, self.method, self.task

    @property
    def cases(self):
        return self.case_plan[self.task]

    def pending_cases(self):
        return [case for case in self.cases if (*self.block, case.trial_id) not in self.results]

    def next_case(self):
        pending = self.pending_cases()
        return pending[self.case_offset % len(pending)] if pending else None

    def context(self, case=None):
        if case is None and self.active is not None:
            case = self.active.case
        fields = {
            "session_id": self.session_id, "participant_id": self.participant_id,
            "method": self.method.value, "task": self.task.name.lower(),
        }
        if case is not None:
            fields.update(trial_id=case.trial_id, trial_number=case.number,
                          condition=case.condition, seed=case.seed)
        return fields

    def start(self, timestamp=None):
        if self.active is not None or not PARTICIPANT_ID.fullmatch(self.participant_id):
            return None
        case = self.next_case()
        if case is not None:
            self.active = ActiveTrial(case, timestamp)
        return case

    def observe_selection(self, selected, timestamp):
        trial = self.active
        if trial is None or trial.started_at is None or trial.case.task != Task.CORRECTION:
            return False
        if selected != trial.case.targets:
            trial.correct_at = None
        elif trial.correct_at is None:
            trial.correct_at = timestamp
            return True
        return False

    def finish(self, selected, timestamp):
        if self.active is None or self.active.started_at is None:
            return None
        trial = self.active
        case = trial.case
        duration = round(timestamp - trial.started_at, 3)
        row = {**self.context(case), **case.layout(), "selected_ids": sorted(selected),
               "prompt_t_s": round(trial.started_at, 3), "submitted_t_s": round(timestamp, 3),
               "time_to_submit_s": duration}
        if case.task == Task.MULTI_OBJECT:
            row.update(completion_time_s=duration, **selection_metrics(selected, case.targets))
        else:
            extra = sorted(selected - case.targets)
            missed = sorted(case.targets - selected)
            success = not extra and not missed
            self.observe_selection(selected, timestamp)
            row.update(
                correct_selection_t_s=round(trial.correct_at, 3) if success else None,
                correction_time_s=round(trial.correct_at - trial.started_at, 3) if success else None,
                correction_success=success,
                correction_actions=trial.correction_actions,
                remaining_incorrect_count=len(extra), remaining_incorrect_ids=extra,
                accidentally_deselected_count=len(missed), accidentally_deselected_ids=missed,
            )
        self.results[(*self.block, case.trial_id)] = row
        self.active = None
        self.case_offset = 0
        return row

    def record_ratings(self, scores, timestamp):
        if self.active is not None or self.pending_cases():
            raise ValueError("Complete the current method and task before rating.")
        if len(scores) != len(WORKLOAD_QUESTIONS) or not all(map(valid_workload_score, scores)):
            raise ValueError("Enter a score from 0 to 100 in steps of 5 for each question.")
        fields = (field for field, _, _ in WORKLOAD_QUESTIONS)
        self.ratings[self.block] = {**self.context(), "rated_at_t_s": round(timestamp, 3),
                                    **dict(zip(fields, scores))}

    def export(self, events, root=Path("study-results")):
        destination = root / self.session_id
        destination.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=destination) as staging:
            files = (("events.csv", EVENT_FIELDS, events),
                     ("trials.csv", TRIAL_FIELDS, self.results.values()),
                     ("ratings.csv", RATING_FIELDS, self.ratings.values()))
            for filename, fields, rows in files:
                with (Path(staging) / filename).open("w", newline="", encoding="utf-8") as file:
                    writer = csv.DictWriter(file, fieldnames=fields)
                    writer.writeheader()
                    writer.writerows(rows)
            for filename, _, _ in files:
                (Path(staging) / filename).replace(destination / filename)
        return destination

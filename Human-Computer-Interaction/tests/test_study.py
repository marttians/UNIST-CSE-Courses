"""Study regression checks through the Pygame event loop and CSV export."""

import csv
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import pygame

import continuous_selection as app
from study import Method, Study, Task, build_cases, selection_metrics


def key(code, mod=0):
    return pygame.event.Event(pygame.KEYDOWN, key=code, mod=mod)


def mouse(pos, event_type=pygame.MOUSEBUTTONDOWN):
    return pygame.event.Event(event_type, button=1, pos=pos)


def center(oid):
    row, col = divmod(oid, app.GRID_COLS)
    return (app.MARGIN_X + col * (app.ICON_W + app.GAP_X) + app.ICON_W // 2,
            app.MARGIN_TOP + row * (app.ICON_H + app.GAP_Y) + app.ICON_H // 2)


def run_app(study, frames):
    quit_event = pygame.event.Event(pygame.QUIT)
    with patch.object(pygame.event, "get", side_effect=[*frames, [quit_event]]):
        app.main(study)


class StudyTests(unittest.TestCase):
    def test_case_plan_is_reproducible_and_layouts_are_distributed(self):
        cases = build_cases()
        self.assertEqual(cases, build_cases())
        self.assertEqual(sorted(len(case.targets) for case in cases[Task.MULTI_OBJECT]), list(range(8, 16)))
        for case in cases[Task.MULTI_OBJECT]:
            cells = {divmod(oid, app.GRID_COLS) for oid in case.targets}
            self.assertEqual({row for row, _ in cells}, set(range(app.GRID_ROWS)))
            cols = {col for _, col in cells}
            self.assertLessEqual(min(cols), 1)
            self.assertGreaterEqual(max(cols), app.GRID_COLS - 2)
            isolated = [cell for cell in cells if all(
                sum(abs(a - b) for a, b in zip(cell, other)) > 1 for other in cells - {cell}
            )]
            self.assertGreaterEqual(len(isolated), 2)
        for near, far in zip(cases[Task.CORRECTION][::2], cases[Task.CORRECTION][1::2]):
            self.assertEqual((near.condition, far.condition), ("near", "far"))
            self.assertEqual(near.targets, far.targets)
            self.assertEqual(near.incorrect_id, far.incorrect_id)
            self.assertEqual(set(near.initial_history) - near.targets, {near.incorrect_id})
        with self.assertRaises(ValueError):
            build_cases(8, 2)

    def test_ctrl_click_metrics_trial_reset_and_shortcut_isolation(self):
        study = Study()
        case = study.cases[0]
        picked = min(case.targets)
        extra = min(set(range(40)) - case.targets)
        ctrl = pygame.KMOD_LCTRL
        run_app(study, [
            [key(pygame.K_1), key(pygame.K_p)],
            [key(pygame.K_s), key(pygame.K_t), key(pygame.K_r), key(pygame.K_2),
             pygame.event.Event(pygame.TEXTINPUT, text="STR2"), key(pygame.K_RETURN)],
            [key(pygame.K_t)],
            [mouse(center(picked)), key(pygame.K_LCTRL, ctrl), mouse(center(picked)),
             mouse(center(extra)), mouse(center(extra)), mouse(center(extra)),
             pygame.event.Event(pygame.KEYUP, key=pygame.K_LCTRL, mod=0)],
            [key(pygame.K_F2), key(pygame.K_2), key(pygame.K_RIGHT), key(pygame.K_t), key(pygame.K_r)],
            [key(pygame.K_RETURN)],
        ])
        row, = study.results.values()
        self.assertEqual(row["participant_id"], "STR2")
        self.assertEqual(row["trial_id"], case.trial_id)
        self.assertEqual(row["method"], Method.CTRL_CLICK.value)
        self.assertEqual(row["selected_ids"], sorted((picked, extra)))
        self.assertEqual((row["tp"], row["fp"], row["fn"]), (1, 1, 7))
        self.assertEqual(row["accuracy"], 1 / 9)
        self.assertEqual(row["miss_rate"], 7 / 8)
        self.assertEqual(row["error_count"], 8)
        self.assertEqual(row["error_rate"], 1.0)
        self.assertGreaterEqual(row["completion_time_s"], 0)
        self.assertEqual(study.next_case().number, 2)
        self.assertFalse(any(obj.selected for obj in app.objects))
        self.assertEqual(app.selection_history, [])

    def test_marquee_replace_add_subtract_and_cancel(self):
        study = Study("P01")
        x0, y0 = center(0)
        x1, y1 = center(1)
        x8, y8 = center(8)
        shift = pygame.KMOD_LSHIFT
        ctrl = pygame.KMOD_LCTRL
        release = pygame.MOUSEBUTTONUP
        run_app(study, [
            [key(pygame.K_2), key(pygame.K_t)],
            [mouse((x1 + 6, y1 + 6)), mouse((x0 - 6, y0 - 6), release)],
            [key(pygame.K_LSHIFT, shift), mouse((x8 - 6, y8 - 6)),
             key(pygame.K_RETURN, shift), mouse((x8 + 6, y8 + 6), release)],
            [key(pygame.K_LCTRL, ctrl), mouse((x0 + 6, y0 + 6)),
             mouse((x0 - 6, y0 - 6), release)],
            [mouse((x8 - 6, y8 - 6)), key(pygame.K_ESCAPE), mouse((x8 + 6, y8 + 6), release)],
            [key(pygame.K_RETURN)],
        ])
        row, = study.results.values()
        self.assertEqual(row["selected_ids"], [1, 8])
        self.assertEqual([event["action"] for event in app.event_log if event["event"] == "marquee_finish"],
                         ["replace", "add", "subtract"])

    def test_seeded_near_and_far_histories_through_all_three_methods(self):
        study = Study("P02", near_depth=3, far_depth=10)
        frames = [[key(pygame.K_F2)]]
        expected = []
        for method_key, method in app.METHOD_KEYS.items():
            frames.append([key(method_key)])
            for case in study.case_plan[Task.CORRECTION]:
                frames.append([key(pygame.K_t)])
                x, y = center(case.incorrect_id)
                if method == Method.CTRL_CLICK:
                    frames.append([key(pygame.K_LCTRL, pygame.KMOD_LCTRL), mouse((x, y))])
                    actions = 1
                elif method == Method.MARQUEE:
                    frames.append([key(pygame.K_LCTRL, pygame.KMOD_LCTRL), mouse((x - 6, y - 6)),
                                   mouse((x + 6, y + 6), pygame.MOUSEBUTTONUP)])
                    actions = 1
                else:
                    frames.append([pygame.event.Event(pygame.MOUSEWHEEL, y=-1)] * case.depth)
                    frames.append([key(pygame.K_SPACE), pygame.event.Event(pygame.MOUSEWHEEL, y=1)])
                    actions = case.depth + 2
                frames.append([key(pygame.K_RETURN)])
                expected.append((method, case, actions))
        run_app(study, frames)
        self.assertEqual(len(study.results), len(expected))
        for method, case, actions in expected:
            with self.subTest(method=method, trial=case.trial_id):
                row = study.results[(study.participant_id, method, case.task, case.trial_id)]
                self.assertEqual(row["initial_history"], list(case.initial_history))
                self.assertEqual(row["traceback_depth"], case.depth)
                self.assertEqual(row["selected_ids"], sorted(case.targets))
                self.assertTrue(row["correction_success"])
                self.assertEqual(row["correction_actions"], actions)
                self.assertLessEqual(row["prompt_t_s"], row["correct_selection_t_s"])
                self.assertLessEqual(row["correct_selection_t_s"], row["submitted_t_s"])
                self.assertLessEqual(row["correction_time_s"], row["time_to_submit_s"])
        traced = [event["obj"] for event in app.event_log if event["event"] == "traceback_deselect"]
        self.assertEqual(traced, [case.incorrect_id for case in study.cases])
        self.assertIsNone(study.next_case())

        with TemporaryDirectory() as temp:
            path = study.export(app.event_log, Path(temp))
            with (path / "trials.csv").open(newline="") as file:
                rows = list(csv.DictReader(file))
            with (path / "events.csv").open(newline="") as file:
                events = list(csv.DictReader(file))
        self.assertEqual(len(rows), len(expected))
        join_fields = ("session_id", "participant_id", "method", "trial_id")
        starts = {tuple(event[field] for field in join_fields)
                  for event in events if event["event"] == "trial_start"}
        self.assertEqual(starts, {tuple(row[field] for field in join_fields) for row in rows})
        self.assertEqual(sum(event["event"] == "correction_reached" for event in events), len(expected))

    def test_correction_failure_and_zero_target_metrics(self):
        study = Study("P03")
        study.task = Task.CORRECTION
        case = study.start(1.0)
        missed = min(case.targets)
        row = study.finish(set(case.initial_history) - {missed}, 3.5)
        self.assertFalse(row["correction_success"])
        self.assertIsNone(row["correction_time_s"])
        self.assertEqual(row["time_to_submit_s"], 2.5)
        self.assertEqual(row["remaining_incorrect_ids"], [case.incorrect_id])
        self.assertEqual(row["accidentally_deselected_ids"], [missed])
        self.assertEqual(row["remaining_incorrect_count"], 1)
        self.assertEqual(row["accidentally_deselected_count"], 1)
        self.assertEqual(selection_metrics(set(), set())["accuracy"], 1.0)
        extra = selection_metrics({0}, set())
        self.assertEqual((extra["accuracy"], extra["miss_rate"], extra["error_rate"]), (0.0, 0.0, 0.0))

    def test_correction_time_uses_the_last_recovery_before_submission(self):
        study = Study("P04")
        study.task = Task.CORRECTION
        case = study.start()
        self.assertIsNone(study.finish(case.targets, 1.0))
        study.active.started_at = 2.0
        self.assertTrue(study.observe_selection(case.targets, 3.0))
        study.observe_selection(set(case.initial_history), 4.0)
        self.assertTrue(study.observe_selection(case.targets, 5.0))
        self.assertFalse(study.observe_selection(case.targets, 6.0))
        row = study.finish(case.targets, 7.0)
        self.assertTrue(row["correction_success"])
        self.assertEqual(row["correct_selection_t_s"], 5.0)
        self.assertEqual(row["correction_time_s"], 3.0)
        self.assertEqual(row["time_to_submit_s"], 5.0)

    def test_post_task_form_and_csv(self):
        study = Study("P05")
        study.task = Task.CORRECTION
        with self.assertRaises(ValueError):
            study.record_ratings([20, 55, 0], 1.0)
        for case in study.cases:
            self.assertEqual(study.start(1.0), case)
            study.finish(case.targets, 2.0)
        with self.assertRaises(ValueError):
            study.record_ratings([20, 54, 0], 3.0)

        enter = key(pygame.K_RETURN)
        with TemporaryDirectory() as temp:
            root = Path(temp)
            export = study.export
            with patch.object(study, "export", side_effect=lambda events: export(events, root)):
                run_app(study, [
                    [key(pygame.K_q)],
                    [key(pygame.K_F1), pygame.event.Event(pygame.TEXTINPUT, text="22"), enter],
                    [key(pygame.K_BACKSPACE), key(pygame.K_BACKSPACE),
                     pygame.event.Event(pygame.TEXTINPUT, text="20"), enter],
                    [pygame.event.Event(pygame.TEXTINPUT, text="55"), enter],
                    [pygame.event.Event(pygame.TEXTINPUT, text="0"), enter],
                    [key(pygame.K_s)],
                ])
            with (root / study.session_id / "ratings.csv").open(newline="") as file:
                row, = csv.DictReader(file)
        self.assertEqual((row["participant_id"], row["method"], row["task"]),
                         ("P05", Method.PATH.value, "correction"))
        self.assertEqual((row["mental_demand"], row["physical_demand"], row["frustration"]), ("20", "55", "0"))


if __name__ == "__main__":
    unittest.main()

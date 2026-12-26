"""
Continuous Path-Based Multi-Object Selection with Trace-back
Team 7 - CSE333 Introduction to HCI

Run with `python continuous_selection.py`. See README.md for study controls.
"""

import argparse
import math
import time
from enum import Enum

import pygame

from study import (
    FAR_DEPTH, GRID_COLS, GRID_ROWS, NEAR_DEPTH, PARTICIPANT_ID, WORKLOAD_QUESTIONS,
    Method, Study, Task, valid_workload_score,
)

# ============================================================
# CONFIG
# ============================================================
WIDTH, HEIGHT = 1100, 780
FPS = 60
ICON_W, ICON_H = 84, 90
MARGIN_X, MARGIN_TOP = 60, 104
GAP_X, GAP_Y = 44, 22
DOUBLE_CLICK_MS = 350
DOUBLE_CLICK_DIST = 14
TRAIL_MAX = 160                 # recent path points kept for the trail

# palette
BG         = (248, 249, 251)
PANEL      = (255, 255, 255)
INK        = (34, 38, 45)
MUTED      = (140, 147, 158)
LINE       = (223, 227, 233)
ACCENT     = (74, 108, 247)     # selection
ACCENT_BG  = (219, 227, 254)
SKIP_CLR   = (240, 150, 40)     # skip mode
TRACE_CLR  = (224, 72, 110)     # trace-back
TARGET_CLR = (46, 184, 138)     # study target outline
REMOVE_CLR = (178, 65, 30)     # incorrectly selected study object
TRAIL_CLR  = (74, 108, 247)


# ============================================================
# DATA MODEL
# ============================================================
class Mode(Enum):
    IDLE = "IDLE"
    DRAWING = "DRAWING"
    SKIP = "SKIP"            # Alt held during drawing (Phuong)
    TRACEBACK = "TRACEBACK"  # wheel scrubbing history (nana)
    MARQUEE = "MARQUEE"


class FileObj:
    def __init__(self, oid, rect):
        self.id = oid
        self.rect = rect
        self.selected = False


# ============================================================
# APP STATE  (the shared skeleton -- everyone reads/writes these)
# ============================================================
objects = []              # list[FileObj]
selection_history = []    # chronological: {"obj_id", "t", "action"}  <- trace-back walks this
path_points = []          # points the cursor swept (for the trail)
event_log = []            # study logging: {"t", "event", ...}
mode = Mode.IDLE
draw_session = 0          # increments each new continuous draw
trace_index = None        # cursor into the fixed TRACE-BACK snapshot
trace_order = []          # stays fixed even when Space deselects an object
trace_positions = {}      # selection coordinates, independent of the fading trail
trace_return_pos = None
trace_return_mode = Mode.IDLE
trace_mouse_visible = None
last_pos = None
last_click = None
marquee_start = None
marquee_end = None
marquee_operation = None

study = Study()
participant_input = None
rating_input = None
rating_scores = []
input_error = ""
hud_msg = ""

t0 = time.perf_counter()


def now():
    return time.perf_counter() - t0


def log(event, **details):
    event_log.append({"t": round(now(), 3), "event": event, **study.context(), **details})


def correction_action(action, steps=1):
    if study.active is not None and study.active.case.task == Task.CORRECTION:
        study.active.correction_actions += steps
        log("correction_action", action=action, steps=steps)


def set_hud(msg):
    global hud_msg
    hud_msg = msg


# ============================================================
# SETUP / HELPERS
# ============================================================
def build_grid():
    objects.clear()
    oid = 0
    for r in range(GRID_ROWS):
        for c in range(GRID_COLS):
            x = MARGIN_X + c * (ICON_W + GAP_X)
            y = MARGIN_TOP + r * (ICON_H + GAP_Y)
            objects.append(FileObj(oid, pygame.Rect(x, y, ICON_W, ICON_H)))
            oid += 1


def object_at(pos):
    for o in objects:
        if o.rect.collidepoint(pos):
            return o
    return None


def seg_points(a, b, step=10):
    """Sample points along a->b so a FAST sweep doesn't skip over files."""
    if a is None:
        return [b]
    dx, dy = b[0] - a[0], b[1] - a[1]
    dist = math.hypot(dx, dy)
    n = max(1, int(dist // step))
    return [(a[0] + dx * i / n, a[1] + dy * i / n) for i in range(1, n + 1)]


def selected_in_order():
    """Selected files ordered by their latest selection, across draw sessions."""
    active = {}
    for h in selection_history:
        oid = h["obj_id"]
        active.pop(oid, None)
        if h["action"] == "select":
            active[oid] = objects[oid]
    return [o for o in active.values() if o.selected]


# ============================================================
# CORE: CONTINUOUS SELECTION   (Olivia)
# ============================================================
def select(o, *, seeded=False):
    if not o.selected:
        o.selected = True
        # Store the crossing point itself: path indices restart each session
        # and older path points are trimmed from the visible trail.
        selection_history.append({
            "obj_id": o.id,
            "t": now(),
            "action": "select",
            "path_index": len(path_points) - 1,
            "pos": path_points[-1] if path_points else o.rect.center,
            "session": draw_session,
        })
        if not seeded:
            log("select", obj=o.id)

def deselect(o):
    if o.selected:
        o.selected = False
        selection_history.append({
            "obj_id": o.id,
            "t": now(),
            "action": "deselect",
            "path_index": len(path_points) - 1
        })
        log("deselect", obj=o.id)

def start_drawing(pos):
    global mode, draw_session, path_points, last_pos, last_click
    clear_traceback()
    mode = Mode.DRAWING
    last_click = None
    draw_session += 1
    path_points = [pos]
    last_pos = pos
    correction_action("path_stroke")
    log("draw_start", session=draw_session)
    set_hud("DRAWING - move to sweep, single-click to finish  (hold Alt = skip)")


def update_drawing(pos, mods=None):
    """On mouse motion while DRAWING: select every file the path crosses."""
    global last_pos, mode
    if mode not in (Mode.DRAWING, Mode.SKIP) or pos == last_pos:
        return
    # While Alt is held we switch to SKIP: the path keeps moving but selects
    # nothing, so you can cross unwanted files to reach non-adjacent ones.
    prev_mode = mode
    if mods is None:
        mods = pygame.key.get_mods()
    skipping = bool(mods & pygame.KMOD_ALT)
    new_mode = Mode.SKIP if skipping else Mode.DRAWING
    
    if prev_mode != new_mode:
        mode = new_mode
        log("mode_change", mode=mode.value)
        if mode == Mode.SKIP:
            set_hud("SKIP MODE ACTIVE (Alt held) - moving freely without selecting")
        else:
            set_hud("RESUMED DRAWING - sweeping and selecting files")

    # Process path movement regardless of mode, but condition selection on drawing state
    for p in seg_points(last_pos, pos):
        path_points.append(p)
        if mode == Mode.DRAWING:
            o = object_at(p)
            if o:
                select(o)
    last_pos = pos
    if len(path_points) > TRAIL_MAX * 4:        # cap trail memory
        del path_points[:len(path_points) - TRAIL_MAX * 4]


def finish_drawing():
    global mode, last_click
    clear_traceback()
    mode = Mode.IDLE
    last_click = None
    log("draw_finish", selected_ids=[o.id for o in objects if o.selected])
    set_hud("Finished - double-click to draw again")


def reset_all(*, record=True):
    global last_pos, last_click
    clear_traceback()
    cancel_marquee()
    for o in objects:
        o.selected = False
    selection_history.clear()
    path_points.clear()
    last_pos = None
    last_click = None
    if record:
        log("reset")
    set_hud("Reset")


# ============================================================
# HOOK: TRACE-BACK   (nana)
# ============================================================
# Wheel DOWN visits selections newest first. Space changes the selection,
# not the snapshot or cursor. Wheel UP returns directly to the saved position.
def clear_traceback():
    """Discard navigation state and restore the system cursor on every exit."""
    global trace_index, trace_return_pos, trace_return_mode, trace_mouse_visible
    if trace_mouse_visible is not None:
        pygame.mouse.set_visible(trace_mouse_visible)
    trace_mouse_visible = None
    trace_index = None
    trace_order.clear()
    trace_positions.clear()
    trace_return_pos = None
    trace_return_mode = Mode.IDLE


def traceback_status():
    target = trace_current()
    if target is None:
        return
    state = "selected" if target.selected else "deselected"
    set_hud(f"TRACE-BACK F{target.id} ({trace_index + 1}/{len(trace_order)}, {state})"
            " - Down: older | Space: deselect | Up/Esc: return")


def traceback_back(steps=1):
    global mode, trace_index, trace_return_pos, trace_return_mode, trace_mouse_visible
    if steps <= 0:
        return
    if mode != Mode.TRACEBACK:
        order = selected_in_order()
        if not order:
            set_hud("No selected files to trace back through!")
            return
        trace_order[:] = order
        for h in selection_history:
            if h["action"] == "select":
                trace_positions[h["obj_id"]] = h.get("pos", objects[h["obj_id"]].rect.center)
        trace_return_mode = mode
        trace_return_pos = (last_pos if mode in (Mode.DRAWING, Mode.SKIP)
                            and last_pos is not None else pygame.mouse.get_pos())
        trace_mouse_visible = pygame.mouse.get_visible()
        pygame.mouse.set_visible(False)
        mode = Mode.TRACEBACK
        trace_index = max(0, len(trace_order) - steps)
    else:
        trace_index = max(0, trace_index - steps)
    correction_action("traceback_older", steps)
    log("traceback_back", index=trace_index, obj=trace_current().id, steps=steps)
    traceback_status()


def traceback_forward(mods=None):
    global mode, last_pos
    if mode != Mode.TRACEBACK:
        return
    return_mode, return_pos = trace_return_mode, trace_return_pos
    if return_mode in (Mode.DRAWING, Mode.SKIP):
        if mods is None:
            mods = pygame.key.get_mods()
        return_mode = Mode.SKIP if mods & pygame.KMOD_ALT else Mode.DRAWING
    # Move the real pointer back before accepting new drawing input. The main
    # loop also ignores stale motion events already fetched in this frame.
    pygame.mouse.set_pos(return_pos)
    pygame.event.clear(pygame.MOUSEMOTION)
    last_pos = return_pos
    clear_traceback()
    mode = return_mode
    correction_action("traceback_return")
    log("traceback_forward", mode=mode.value, pos=return_pos)
    set_hud(f"Returned to saved position - {mode.value}")


def traceback_deselect():
    target = trace_current()
    if target is None:
        return
    correction_action("traceback_deselect")
    if target.selected:
        deselect(target)
        log("traceback_deselect", obj=target.id)
    traceback_status()


def trace_current():
    """The current snapshot object, even after Space deselects it."""
    if mode != Mode.TRACEBACK or trace_index is None:
        return None
    return trace_order[trace_index] if 0 <= trace_index < len(trace_order) else None


# ============================================================
# BASELINES AND STUDY CONTROLS
# ============================================================
def toggle_file(pos):
    o = object_at(pos)
    if o is not None:
        correction_action("ctrl_click")
        if o.selected:
            deselect(o)
        else:
            select(o)


def start_marquee(pos, mods):
    global mode, marquee_start, marquee_end, marquee_operation
    mode = Mode.MARQUEE
    marquee_start = marquee_end = pos
    if mods & pygame.KMOD_CTRL:
        marquee_operation = "subtract"
    elif mods & pygame.KMOD_SHIFT:
        marquee_operation = "add"
    else:
        marquee_operation = "replace"
    set_hud(f"Marquee {marquee_operation} - release to apply or Esc to cancel")


def marquee_rect():
    x, y = marquee_start
    end_x, end_y = marquee_end
    return pygame.Rect(min(x, end_x), min(y, end_y), abs(end_x - x) + 1, abs(end_y - y) + 1)


def cancel_marquee():
    global mode, marquee_start, marquee_end, marquee_operation
    mode = Mode.IDLE
    marquee_start = marquee_end = marquee_operation = None


def finish_marquee(pos):
    global marquee_end
    marquee_end = pos
    if math.dist(marquee_start, pos) < 4:
        cancel_marquee()
        set_hud("Drag to draw a selection rectangle")
        return
    area = marquee_rect()
    correction_action(f"marquee_{marquee_operation}")
    for o in objects:
        inside = area.colliderect(o.rect)
        if inside:
            if marquee_operation == "subtract":
                deselect(o)
            else:
                select(o)
        elif marquee_operation == "replace":
            deselect(o)
    log("marquee_finish", action=marquee_operation, pos=list(area),
        selected_ids=[o.id for o in objects if o.selected])
    cancel_marquee()
    set_hud("Marquee applied")


def start_trial():
    if study.active is not None:
        set_hud("Trial in progress. Press Enter to submit.")
        return
    if not PARTICIPANT_ID.fullmatch(study.participant_id):
        begin_participant_input()
        return
    case = study.start()
    if case is None:
        set_hud("All trials in this block are complete. Choose another method or task.")
        return
    reset_all(record=False)
    for oid in case.initial_history:
        select(objects[oid], seeded=True)
    set_hud("")


def show_trial_prompt():
    trial = study.active
    if trial is not None and trial.started_at is None:
        trial.started_at = now()
        log("trial_start", prompt_t_s=round(trial.started_at, 3), **trial.case.layout())


def selected_ids():
    return {o.id for o in objects if o.selected}


def observe_correction():
    trial = study.active
    if trial is not None and trial.case.task == Task.CORRECTION:
        timestamp = now()
        if study.observe_selection(selected_ids(), timestamp):
            log("correction_reached", correct_selection_t_s=round(timestamp, 3))


def submit_trial():
    if study.active is None:
        set_hud("Press T to start a trial")
        return
    if mode == Mode.MARQUEE:
        set_hud("Release the marquee or press Esc before submitting")
        return
    submitted_at = now()
    selected = selected_ids()
    log("trial_submit", selected_ids=sorted(selected), submitted_t_s=round(submitted_at, 3))
    row = study.finish(selected, submitted_at)
    reset_all(record=False)
    if "correction_success" in row:
        if row["correction_success"]:
            set_hud(f"{row['trial_id']} corrected in {row['correction_time_s']:.3f}s")
        else:
            set_hud(f"{row['trial_id']} submitted in {row['time_to_submit_s']:.3f}s - selection did not match")
    else:
        set_hud(f"{row['trial_id']} submitted in {row['completion_time_s']:.3f}s - "
                f"{row['tp']} targets, {row['fp']} extra, {row['fn']} missed")


def save_logs():
    try:
        destination = study.export(event_log)
    except OSError as error:
        set_hud(f"CSV export failed: {error.strerror or error}")
    else:
        set_hud(f"Saved CSV files in {destination}")


def begin_participant_input():
    global participant_input, input_error
    reset_all(record=False)
    participant_input = study.participant_id
    input_error = ""
    pygame.key.start_text_input()


def edit_participant(event):
    global participant_input, input_error
    if event.type == pygame.TEXTINPUT:
        participant_input = (participant_input + event.text)[:24]
        input_error = ""
    elif event.type == pygame.KEYDOWN:
        if event.key == pygame.K_BACKSPACE:
            participant_input = participant_input[:-1]
            input_error = ""
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if not PARTICIPANT_ID.fullmatch(participant_input):
                input_error = "Enter 1-24 letters, digits, hyphens or underscores."
                return
            if study.participant_id != participant_input:
                study.participant_id = participant_input
                study.case_offset = 0
            set_hud("Participant set. Press T to start the selected trial.")
            participant_input = None
            pygame.key.stop_text_input()
        elif event.key == pygame.K_ESCAPE:
            participant_input = None
            pygame.key.stop_text_input()


def begin_ratings():
    global rating_input, input_error
    if study.pending_cases():
        set_hud("Complete this method and task before rating your workload.")
        return
    reset_all(record=False)
    rating_input = ""
    rating_scores.clear()
    input_error = ""
    pygame.key.start_text_input()


def edit_ratings(event):
    global rating_input, input_error
    if event.type == pygame.TEXTINPUT and event.text.isascii() and event.text.isdigit():
        rating_input = (rating_input + event.text)[:3]
        input_error = ""
    elif event.type == pygame.KEYDOWN:
        if event.key == pygame.K_BACKSPACE:
            rating_input = rating_input[:-1]
            input_error = ""
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if not rating_input or not valid_workload_score(int(rating_input)):
                input_error = "Enter a multiple of 5 from 0 to 100."
                return
            rating_scores.append(int(rating_input))
            rating_input = ""
            input_error = ""
            if len(rating_scores) == len(WORKLOAD_QUESTIONS):
                study.record_ratings(rating_scores, now())
                rating_input = None
                pygame.key.stop_text_input()
                set_hud("Workload ratings recorded. Press S to export.")
        elif event.key == pygame.K_ESCAPE:
            rating_input = None
            pygame.key.stop_text_input()


# ============================================================
# RENDERING  (the "visualization")
# ============================================================
def draw_file(screen, font, o):
    case = study.active.case if study.active is not None else None
    if case and case.task == Task.MULTI_OBJECT and o.id in case.targets:
        pygame.draw.rect(screen, TARGET_CLR, o.rect.inflate(10, 10), 2, border_radius=12)
    fill = ACCENT_BG if o.selected else PANEL
    border = ACCENT if o.selected else LINE
    pygame.draw.rect(screen, fill, o.rect, border_radius=10)
    pygame.draw.rect(screen, border, o.rect, 2, border_radius=10)
    fold = [(o.rect.right - 20, o.rect.top + 2),                      # folded corner
            (o.rect.right - 2, o.rect.top + 2),
            (o.rect.right - 2, o.rect.top + 18)]
    pygame.draw.polygon(screen, border, fold)
    lbl = font.render(f"F{o.id}", True, INK if o.selected else MUTED)
    screen.blit(lbl, lbl.get_rect(center=(o.rect.centerx, o.rect.bottom - 16)))
    if case and o.id == case.incorrect_id:
        pygame.draw.rect(screen, REMOVE_CLR, o.rect.inflate(18, 18), 3, border_radius=14)
        label = font.render("REMOVE", True, REMOVE_CLR)
        screen.blit(label, label.get_rect(midtop=(o.rect.centerx, o.rect.top + 8)))
    if trace_current() is o:                                         # trace-back ring
        pygame.draw.rect(screen, TRACE_CLR, o.rect.inflate(12, 12), 3, border_radius=12)


def draw_trail(screen):
    if len(path_points) < 2:
        return
    pts = path_points[-TRAIL_MAX:]
    surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    clr = SKIP_CLR if mode == Mode.SKIP else TRAIL_CLR
    n = len(pts)
    for i in range(1, n):
        a = int(200 * i / n)                                         # fade older points
        pygame.draw.line(surf, (*clr, a), pts[i - 1], pts[i], 4)
    screen.blit(surf, (0, 0))


def draw_traceback(screen):
    """Draw a chronological guide and a virtual cursor at the historical pick."""
    target = trace_current()
    if target is None:
        return
    points = [trace_return_pos]
    points.extend(trace_positions[o.id] for o in reversed(trace_order[trace_index:]))
    surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    if len(points) > 1:
        pygame.draw.lines(surf, (*TRACE_CLR, 130), False, points, 3)
    pygame.draw.circle(surf, TRACE_CLR, trace_return_pos, 6, 2)
    screen.blit(surf, (0, 0))
    x, y = trace_positions[target.id]
    cursor = [(x, y), (x + 7, y + 24), (x + 12, y + 15), (x + 24, y + 11)]
    pygame.draw.polygon(screen, INK, cursor)
    pygame.draw.polygon(screen, TRACE_CLR, cursor, 3)


METHOD_HELP = {
    Method.CTRL_CLICK: "Ctrl+click a file to toggle its selection.",
    Method.MARQUEE: "Drag to replace selection  |  Shift+drag to add  |  Ctrl+drag to remove",
    Method.PATH: "Double-click to draw  |  Click to finish  |  Alt to skip  |  "
                 "Wheel down to trace back  |  Space to remove  |  Wheel up / Esc to return",
}
METHOD_KEYS = {pygame.K_1: Method.CTRL_CLICK, pygame.K_2: Method.MARQUEE, pygame.K_3: Method.PATH}
TASK_KEYS = {pygame.K_F1: Task.MULTI_OBJECT, pygame.K_F2: Task.CORRECTION}


def draw_marquee(screen):
    if mode != Mode.MARQUEE:
        return
    area = marquee_rect()
    color = REMOVE_CLR if marquee_operation == "subtract" else ACCENT
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    pygame.draw.rect(overlay, (*color, 34), area)
    screen.blit(overlay, (0, 0))
    pygame.draw.rect(screen, color, area, 2)


def draw_hud(screen, font, big):
    screen.blit(big.render(study.method.value, True, INK), (MARGIN_X, 22))
    title = big.render(study.task.value, True, INK)
    screen.blit(title, title.get_rect(topright=(WIDTH - MARGIN_X, 22)))
    clr = {Mode.IDLE: MUTED, Mode.DRAWING: ACCENT, Mode.SKIP: SKIP_CLR,
           Mode.TRACEBACK: TRACE_CLR, Mode.MARQUEE: ACCENT}[mode]
    badge = font.render(mode.value, True, (255, 255, 255))
    box = badge.get_rect(topleft=(MARGIN_X, 58)).inflate(16, 8)
    pygame.draw.rect(screen, clr, box, border_radius=8)
    screen.blit(badge, badge.get_rect(center=box.center))
    sel = sum(o.selected for o in objects)
    screen.blit(font.render(f"selected: {sel}", True, MUTED), (box.right + 16, box.centery - 8))

    pending_count = len(study.pending_cases())
    case = study.active.case if study.active is not None else study.next_case()
    progress = f"{len(study.cases) - pending_count}/{len(study.cases)} submitted"
    if case is None:
        trial_label = "Block complete"
    else:
        state = "In progress" if study.active is not None else "Next"
        trial_label = f"{state} trial {case.number}/{len(study.cases)} ({case.trial_id})"
        if case.task == Task.CORRECTION:
            trial_label += f" · {case.condition.title()}"
    participant = f"Participant {study.participant_id}" if study.participant_id else "P to set participant"
    status = font.render(f"{participant}  |  {trial_label}  |  {progress}", True, INK)
    screen.blit(status, status.get_rect(topright=(WIDTH - MARGIN_X, 58)))

    if study.active is None:
        if not study.participant_id:
            instruction = "Practice on the grid or press P to set a participant ID."
        elif case is None:
            if study.block in study.ratings:
                instruction = "Ratings recorded. Choose the next method or task."
            else:
                instruction = "This block is complete. Press Q for the post-task workload ratings."
        else:
            instruction = "Practice between trials. Press T to start the next trial."
    elif case.task == Task.MULTI_OBJECT:
        instruction = f"Select the {len(case.targets)} files outlined in green, then press Enter."
    else:
        instruction = f"Remove F{case.incorrect_id} and keep all other selected files. Press Enter to submit."
    screen.blit(font.render(instruction, True, INK), (MARGIN_X, HEIGHT - 114))
    screen.blit(font.render(METHOD_HELP[study.method], True, INK), (MARGIN_X, HEIGHT - 88))
    keys = ("1 Ctrl+Click  /  2 Marquee  /  3 Path  |  F1 / F2 Task  |  Left / Right Trial  |  "
            "P Participant  |  T Start  |  Enter Submit  |  R Reset practice  |  S Export")
    screen.blit(font.render(keys, True, INK), (MARGIN_X, HEIGHT - 63))
    if hud_msg:
        screen.blit(font.render(hud_msg, True, INK), (MARGIN_X, HEIGHT - 38))


def draw_text_input(screen, font, big):
    if rating_input is not None:
        _, label, question = WORKLOAD_QUESTIONS[len(rating_scores)]
        title = f"{label} ({len(rating_scores) + 1}/{len(WORKLOAD_QUESTIONS)})"
        value = rating_input
        hint = "0 (very low) to 100 (very high) in steps of 5."
    else:
        title = "Participant ID"
        value = participant_input
        question = "Enter the participant's assigned study ID."
        hint = "Use 1–24 letters, digits, hyphens or underscores."
    shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    shade.fill((34, 38, 45, 106))
    screen.blit(shade, (0, 0))
    panel = pygame.Rect(0, 0, 480, 198)
    panel.center = (WIDTH // 2, HEIGHT // 2)
    pygame.draw.rect(screen, PANEL, panel, border_radius=12)
    x, y = panel.left + 24, panel.top + 20
    screen.blit(big.render(title, True, INK), (x, y))
    screen.blit(font.render(question, True, INK), (x, y + 34))
    field = pygame.Rect(x, y + 61, panel.width - 48, 42)
    pygame.draw.rect(screen, ACCENT, field, 2, border_radius=6)
    screen.blit(font.render(f"{value}|", True, INK), (x + 12, field.y + 12))
    screen.blit(font.render(input_error or hint, True, REMOVE_CLR if input_error else INK), (x, y + 113))
    screen.blit(font.render("Enter to confirm  |  Esc to cancel", True, INK), (x, y + 140))


# ============================================================
# MAIN LOOP
# ============================================================
def left_click(pos, mods):
    global last_click
    if study.method == Method.CTRL_CLICK:
        if mods & pygame.KMOD_CTRL:
            toggle_file(pos)
    elif study.method == Method.MARQUEE:
        start_marquee(pos, mods)
    elif mode in (Mode.DRAWING, Mode.SKIP):
        finish_drawing()
    else:
        tick = pygame.time.get_ticks()
        if last_click is not None:
            prev_tick, prev_pos = last_click
            if tick - prev_tick < DOUBLE_CLICK_MS and math.dist(pos, prev_pos) < DOUBLE_CLICK_DIST:
                start_drawing(pos)
                return
        last_click = tick, pos


def practice_reset():
    if study.active is None:
        reset_all()
    else:
        set_hud("Reset is available between trials. Press Enter to submit.")


def handle_key(key, mods):
    """Handle keyboard input and report a trace-back pointer warp."""
    if key == pygame.K_ESCAPE:
        if mode == Mode.TRACEBACK:
            traceback_forward(mods)
            return True
        if mode in (Mode.DRAWING, Mode.SKIP):
            finish_drawing()
        elif mode == Mode.MARQUEE:
            cancel_marquee()
            set_hud("Marquee cancelled")
    elif key == pygame.K_SPACE and study.method == Method.PATH:
        traceback_deselect()
    elif not mods & (pygame.KMOD_CTRL | pygame.KMOD_ALT | pygame.KMOD_GUI):
        if key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            submit_trial()
        elif key == pygame.K_t:
            start_trial()
        elif key == pygame.K_r:
            practice_reset()
        elif key in (*METHOD_KEYS, *TASK_KEYS, pygame.K_p, pygame.K_s, pygame.K_q,
                     pygame.K_LEFT, pygame.K_RIGHT):
            if study.active is not None:
                set_hud("Trial in progress. Press Enter to submit before changing settings or exporting.")
            elif key in METHOD_KEYS or key in TASK_KEYS:
                study.method = METHOD_KEYS.get(key, study.method)
                study.task = TASK_KEYS.get(key, study.task)
                study.case_offset = 0
                reset_all(record=False)
                set_hud("")
            elif key == pygame.K_p:
                begin_participant_input()
            elif key == pygame.K_s:
                save_logs()
            elif key == pygame.K_q:
                begin_ratings()
            elif study.next_case() is not None:
                study.case_offset += 1 if key == pygame.K_RIGHT else -1
                set_hud("")
    return False


def main(study_session=None):
    global study, last_click, marquee_end
    global participant_input, rating_input
    study = study_session if study_session is not None else Study()
    participant_input = None
    rating_input = None
    event_log.clear()
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Team 7 - File Selection Study")
    pygame.key.stop_text_input()
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("Arial", 16)
    big = pygame.font.SysFont("Arial", 22, bold=True)
    reset_all(record=False)
    build_grid()
    set_hud("")

    running = True
    while running:
        ignore_motion = False
        mods = pygame.key.get_mods()
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
                break

            if e.type in (pygame.KEYDOWN, pygame.KEYUP):
                mods = getattr(e, "mod", mods)

            if participant_input is not None:
                edit_participant(e)
                continue
            if rating_input is not None:
                edit_ratings(e)
                continue
            if study.active is not None and study.active.started_at is None:
                continue

            if e.type == pygame.MOUSEBUTTONDOWN:
                if e.button == 1:
                    left_click(e.pos, mods)
                elif e.button == 3:
                    practice_reset()
            elif e.type == pygame.MOUSEBUTTONUP and e.button == 1 and mode == Mode.MARQUEE:
                finish_marquee(e.pos)

            elif e.type == pygame.MOUSEMOTION:
                if not ignore_motion and mode in (Mode.DRAWING, Mode.SKIP):
                    update_drawing(e.pos, mods)
                elif mode == Mode.MARQUEE:
                    marquee_end = e.pos

            elif e.type == pygame.MOUSEWHEEL and study.method == Method.PATH:
                if e.y < 0:
                    traceback_back(-e.y)
                elif e.y > 0 and mode == Mode.TRACEBACK:
                    traceback_forward(mods)
                    ignore_motion = True

            elif e.type == pygame.WINDOWFOCUSLOST:
                last_click = None
                if mode == Mode.MARQUEE:
                    cancel_marquee()
                    set_hud("Marquee cancelled")

            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE and mode == Mode.IDLE and study.active is None:
                    running = False
                    break
                ignore_motion = handle_key(e.key, mods) or ignore_motion

            observe_correction()

        screen.fill(BG)
        for o in objects:
            draw_file(screen, font, o)
        draw_trail(screen)
        draw_traceback(screen)
        draw_marquee(screen)
        draw_hud(screen, font, big)
        if participant_input is not None or rating_input is not None:
            draw_text_input(screen, font, big)
        pygame.display.flip()
        if running:
            show_trial_prompt()
        clock.tick(FPS)

    clear_traceback()
    pygame.quit()


def study_arguments():
    parser = argparse.ArgumentParser(description="Run the Team 7 file selection study.")
    parser.add_argument("--participant", default="", help="participant ID (also editable with P)")
    parser.add_argument("--near-depth", type=int, default=NEAR_DEPTH, help="near depth (default: %(default)s)")
    parser.add_argument("--far-depth", type=int, default=FAR_DEPTH, help="far depth (default: %(default)s)")
    args = parser.parse_args()
    if args.participant and not PARTICIPANT_ID.fullmatch(args.participant):
        parser.error("participant ID must be 1-24 letters, digits, hyphens or underscores")
    try:
        return Study(args.participant, args.near_depth, args.far_depth)
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main(study_arguments())

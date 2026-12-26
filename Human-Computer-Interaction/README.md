# Continuous Path-Based Multi-Object Selection with Trace-back
### Team 7 — CSE333 Introduction to HCI

A new `interaction technique(상호작용 기법)` for selecting **many scattered files at once**.
Instead of clicking every file one by one (`Ctrl+Click`) or dragging a box that grabs
unwanted items (`rectangular selection(사각형 선택)`), the user draws **one continuous
path** through the files they want.

`continuous_selection.py` runs the three selection methods on the same grid.
`study.py` defines the trial cases, progress, scoring, and CSV export.

---

## 1. What is done (status)

| Part | 설명 | Owner | Status |
|---|---|---|---|
| `continuous drawing(연속 그리기)` | draw a path, files under it get selected | Olivia | ✅ **done** |
| `alt-skip(건너뛰기)` | hold Alt to cross unwanted files without selecting | Phuong | ✅ **done** |
| `trace-back(되짚기)` | wheel back through history, Space to undo a pick | nana | ✅ **done** |
| `enclosing loop(올가미 선택)` + smoothing | lasso for huge selections (tentative) | — | ⬜ optional |
| Baselines | Ctrl+Click and rectangular marquee selection | (shared) | ✅ **done** |
| `study logging(실험 로깅)` | track both tasks and export trial scores and interaction events | (shared) | ✅ **done** |

---

## 2. How to run

```bash
python -m pip install -r requirements.txt
python continuous_selection.py
```
A window opens showing the 8×5 grid of 40 file icons (F0–F39). Use Python 3.12
to match the tested environment.

---

## 3. Controls

| Proposed method input | Action | 설명 |
|---|---|---|
| **double-click** | start drawing | 연속 선택 시작 |
| **move mouse** | sweep-select | 경로가 지나는 파일 선택 |
| **single click** | finish | 그리기 종료 |
| **hold Alt** | skip | 선택 일시 중단 |
| **wheel down** | trace-back | newest selection first, then one older object per step |
| **Space** | deselect | remove the current pick; trace cursor stays in place |
| **wheel up / Esc during trace-back** | return | jump to the saved position and keep corrections |

| Study input | Action |
|---|---|
| **1 / 2 / 3** | Switch to Ctrl+Click, Rectangular Marquee, or Continuous Path Selection |
| **F1 / F2** | Choose Multi-object Selection or Traceback Correction |
| **Left / Right** | Browse pending trials in the selected method and task |
| **P** | Set the participant ID. Enter confirms and Esc cancels |
| **T** | Start the trial shown at the top of the window |
| **Enter** | Submit the current selection and clear the grid for the next trial |
| **R / right-click** | Clear the practice selection between trials |
| **Q** | Record workload ratings after completing a method and task |
| **S** | Export CSV files between trials |

In **Ctrl+Click**, hold Ctrl and click a file to toggle it. In **Rectangular
Marquee**, drag a rectangle to replace the selection with the files it touches.
Hold Shift when starting a drag to add files, or Ctrl to remove them. Release
the mouse to apply the rectangle. Esc cancels a drag.

---

## 4. What `continuous selection(연속 선택)` does (the finished part)

In plain words:

1. You **double-click** on the file area → drawing starts.
2. You **move the mouse**. Every file the cursor passes over turns blue (`selected(선택됨)`).
3. A faint line (`trail(이동 경로)`) shows where you have been — so you can see what you swept.
4. You **click once** → drawing ends.

Behind the scenes, every pick is written into a `selection history(선택 기록)` in order.
That ordered record is what lets `trace-back(되짚기)` rewind later. A key detail: when the
mouse moves fast, the code fills in points **between** frames (`seg_points`), so a quick
sweep never skips a file by jumping over it.

---

## 5. How it works inside (for teammates extending it)

Everything shares four structures at the top of the file:

| Structure | 역할 |
|---|---|
| `objects` | the file icons (id, position, selected?) — `파일 목록` |
| `selection_history` | chronological log of every select/deselect — `선택 기록` ← trace-back walks this |
| `path_points` | points the cursor swept — used to draw the `trail(이동 경로)` |
| `event_log` | timestamped, trial-tagged events for the study — `실험 로그` |

Modes are a simple `state machine(상태 머신)`:
`IDLE` → `DRAWING` → (`SKIP` while Alt held) → `TRACEBACK` (while wheeling).
The `MODE` badge at the top-left always shows the current mode — this is the
`visibility / feedback(가시성·피드백)` principle from class, so the user never loses track
of which mode they are in.

---

## 6. Traceback

Trace-back uses a fixed snapshot of the selected objects in chronological order:

1. Wheel down enters at the newest selected object. Further steps move backward;
   navigation stops at the oldest object. No middle-click is needed.
2. A pink cursor and outline identify the current object. A pink guide connects the
   visited selection positions; a small circle marks the saved return position.
3. Space deselects only the current object. It stays under the trace cursor, so repeated
   Space presses do nothing. Even after removing every selection, wheel up still returns.
4. Wheel up or Esc immediately returns the pointer to its saved position, keeping all
   corrections. An active drawing resumes, with Alt controlling skip mode; a finished
   drawing stays idle. Mouse motion during trace-back does not select anything.

For example, after selecting `A → B → C → D → E → H → F`, wheel down visits F, then H.
Space removes H without moving the trace cursor. Wheel up returns to the saved drawing
position at F, and H remains deselected.

Selection order uses the latest selection event for each object, so it remains correct
across multiple drawings, fading-trail trimming, and deselection followed by reselection.

---

## 7. Study harness (`user study(사용자 실험)` support)

Set a participant ID with **P** or `--participant P01`. Select a method and task,
then press **T**. The header displays the active or next trial and the number of
submitted trials for that method and task. Repeat across the three methods and
two tasks for 36 trials per participant. Choose the block order with **1–3** and
**F1/F2**, and use **Left/Right** to choose the order of pending cases. During a
trial, the method, case, and participant are locked. **Enter** records the current
selection, clears it, and advances to the next pending case.

### Session procedure

Use the practice grid before each technique's first scored trial. Show how to select
scattered files and remove one while keeping the others. Give each participant the
same practice instructions, then complete Task 1 and Task 2 for each technique in
the assigned order. Press **Q** after the last trial of each task to collect ratings
while that method and task are still displayed.

Assign method orders by enrollment order. Cycle through `1–2–3`, `2–3–1`,
`3–1–2`, `1–3–2`, `3–2–1`, and `2–1–3` using the method keys above.

### Task 1 · Multi-object Selection

Each method uses the same eight fixed-seed layouts, covering every target count
from 8 to 15. Each layout spans all five rows and includes isolated targets.
Select the files outlined in green and submit with **Enter**. Timing runs from
the first frame that displays the prompt to submission. The trial CSV records
completion time in seconds, the target count, true positives (`tp`), false
positives (`fp`), false negatives (`fn`), and the total error count (`fp + fn`).
It also records these rates.

| Metric | Formula | Zero denominator |
|---|---|---|
| Accuracy | `tp / (tp + fp + fn)` | `1.0` when both sets are empty |
| Miss rate | `fn / target_count` | `0.0` |
| Error rate | `(fp + fn) / target_count` | `0.0` |

The layout columns describe how far apart targets are and how closely they border
distractors. `mean_nearest_target_grid_steps` averages each target's horizontal
plus vertical distance to its nearest other target. `adjacent_distractor_ratio`
is the share of in-grid horizontal and vertical neighbors of targets that are distractors.

### Task 2 · Traceback Correction

Each trial starts with 12 files selected. Remove the file marked **REMOVE** and
keep the other 11 selected. Use Ctrl+Click to toggle it off, Ctrl+drag a marquee
around it, or use the wheel and Space to remove it with the proposed method. For
the proposed method, scroll up to return after removing the file, then submit.
Each layout appears once in Near and once in Far. The visible selections and
marked file match across the two conditions. The marked file's position in the
actual selection history changes. Depth is counted from the newest file, which
is reached on the first downward wheel step.

The default Near and Far depths are 2 and 8. To change them, use
`python continuous_selection.py --participant P01 --near-depth 3 --far-depth 10`.
Valid depths satisfy `1 <= near < far <= 12`.

Correction time runs from the displayed prompt to the last change that produced
the exact expected selection before submission. When a trial fails, the correction
time field is blank and `time_to_submit_s` still records the attempt duration.
The trial CSV also records exact-match success, configured depth, correction
actions, and the counts and IDs of extra or missing files at submission.
One correction action is a Ctrl+Click on a file, a committed marquee drag, a
started path stroke, a downward wheel step within traceback, a Space press on a
traceback object, or a return from traceback. The count includes attempts that
leave the selection unchanged, such as pressing Space twice on the same object.

### CSV export

Press **S** between trials. The app writes `events.csv`, `trials.csv`, and `ratings.csv` to
`study-results/<session_id>/`. Repeated exports update the files for that
session. Keep the app open across tasks for the same participant and export
before closing. Join events to trials by `session_id`, `participant_id`, `method`,
and `trial_id`. Trial rows contain the seed, target IDs, starting history, submitted
IDs, and the prompt and submission timestamps on the same session clock.

`ratings.csv` stores one row per participant, method, and task. It records the
three NASA-TLX dimensions specified in the half report: mental demand, physical
demand, and frustration. Each rating runs from 0 to 100 in increments of 5. Use
the three subscale scores as separate self-reported measures. [NASA-TLX manual](https://ntrs.nasa.gov/citations/20000021488)

---

## 8. Mapping to the pre-proposal PPT

| Pre-proposal slide | Implemented as |
|---|---|
| Continuous drawing: double-click, move cursor | ✅ `start_drawing` + `update_drawing` |
| Skipping: hold Alt | ✅ `update_drawing` |
| Trace-back: wheel back / Space deselect / wheel forward return | ✅ `traceback_*` functions |
| Enclosing loop + smoothing *(tentative)* | ⬜ left for later, as marked tentative |
| Language: Python / Input: mouse, monitor | ✅ Python + pygame, mouse-driven |
| Scenario: scattered files in cluttered library | ✅ 40-file grid |

## 9. Regression checks

With pygame installed, run from the project directory:

```bash
python -m unittest discover -s tests -v
```

The tests use pygame's dummy display driver and require no visible window.

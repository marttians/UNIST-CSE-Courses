"""Trace-back interaction regressions, using pygame's headless video driver.

Run from the repository root:
    python -m unittest discover -s tests -v
"""

import os
import unittest
from unittest import mock

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import pygame

import continuous_selection as app


class TracebackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((app.WIDTH, app.HEIGHT))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.mods = 0
        self.mouse_pos = (20, 20)
        self.cursor_visible = True
        self.patchers = [
            mock.patch.object(pygame.key, "get_mods", side_effect=lambda: self.mods),
            mock.patch.object(
                pygame.mouse, "get_pos", side_effect=lambda: self.mouse_pos
            ),
            mock.patch.object(
                pygame.mouse, "set_pos", side_effect=self.set_mouse_position
            ),
            mock.patch.object(
                pygame.mouse, "get_visible", side_effect=lambda: self.cursor_visible
            ),
            mock.patch.object(
                pygame.mouse, "set_visible", side_effect=self.set_cursor_visibility
            ),
        ]
        for patcher in self.patchers:
            patcher.start()
        app.reset_all()
        app.build_grid()
        app.event_log.clear()

    def tearDown(self):
        app.reset_all()
        for patcher in reversed(self.patchers):
            patcher.stop()

    def set_mouse_position(self, position):
        self.mouse_pos = tuple(position)

    def set_cursor_visibility(self, visible):
        previous = self.cursor_visible
        self.cursor_visible = bool(visible)
        return previous

    def select_files(self, *object_ids):
        for object_id in object_ids:
            app.select(app.objects[object_id])

    def selected_ids(self):
        return [obj.id for obj in app.selected_in_order()]

    def start_with_selection(self, *object_ids):
        app.start_drawing(self.mouse_pos)
        self.select_files(*object_ids)

    def test_empty_history_leaves_current_mode_and_cursor_unchanged(self):
        for entry_mode in (app.Mode.IDLE, app.Mode.DRAWING, app.Mode.SKIP):
            with self.subTest(mode=entry_mode):
                app.reset_all()
                if entry_mode != app.Mode.IDLE:
                    app.start_drawing((20, 20))
                    self.mods = pygame.KMOD_ALT if entry_mode == app.Mode.SKIP else 0
                    app.update_drawing((30, 20))
                position = app.last_pos

                app.traceback_back()

                self.assertEqual(app.mode, entry_mode)
                self.assertIsNone(app.trace_current())
                self.assertEqual(app.last_pos, position)
                self.assertTrue(self.cursor_visible)

    def test_backward_navigation_uses_selection_order_and_stops_at_oldest(self):
        self.select_files(4, 1, 7)

        for expected in (7, 1, 4, 4):
            app.traceback_back()
            self.assertEqual(app.trace_current().id, expected)
            self.assertEqual(app.mode, app.Mode.TRACEBACK)

        self.assertEqual(self.selected_ids(), [4, 1, 7])
        self.assertFalse(self.cursor_visible)

    def test_multiple_wheel_steps_include_entry_and_clamp_at_oldest(self):
        self.select_files(3, 1, 5, 0, 2)

        app.traceback_back(steps=3)
        self.assertEqual(app.trace_current().id, 5)

        app.traceback_back(steps=100)
        self.assertEqual(app.trace_current().id, 3)
        self.assertEqual(self.selected_ids(), [3, 1, 5, 0, 2])

    def test_space_keeps_cursor_on_corrected_object_and_repeated_space_is_inert(self):
        self.select_files(0, 1, 2)
        app.traceback_back(steps=2)
        target = app.trace_current()

        app.traceback_deselect()

        self.assertIs(app.trace_current(), target)
        self.assertFalse(target.selected)
        self.assertEqual(self.selected_ids(), [0, 2])
        history_after_correction = list(app.selection_history)
        events_after_correction = list(app.event_log)

        app.traceback_deselect()

        self.assertEqual(app.selection_history, history_after_correction)
        self.assertEqual(app.event_log, events_after_correction)
        self.assertIs(app.trace_current(), target)

        app.traceback_back()
        self.assertEqual(app.trace_current().id, 0)

    def test_oldest_object_remains_highlighted_after_deselection(self):
        self.select_files(0, 1)
        app.traceback_back(steps=2)

        app.traceback_deselect()
        app.traceback_back()

        self.assertEqual(app.trace_current().id, 0)
        self.assertFalse(app.trace_current().selected)
        self.assertEqual(self.selected_ids(), [1])
        self.assertEqual(app.mode, app.Mode.TRACEBACK)

    def test_only_selection_can_be_removed_without_losing_trace_cursor(self):
        self.start_with_selection(5)
        app.traceback_back()

        app.traceback_deselect()

        self.assertEqual(self.selected_ids(), [])
        self.assertEqual(app.trace_current().id, 5)
        self.assertEqual(app.mode, app.Mode.TRACEBACK)

        app.traceback_forward()
        self.assertEqual(app.mode, app.Mode.DRAWING)
        self.assertIsNone(app.trace_current())
        self.assertTrue(self.cursor_visible)

    def test_all_selections_can_be_removed_in_one_traceback_session(self):
        self.select_files(0, 1, 2)
        app.traceback_back()

        for expected in (2, 1, 0):
            self.assertEqual(app.trace_current().id, expected)
            app.traceback_deselect()
            self.assertEqual(app.trace_current().id, expected)
            app.traceback_back()

        self.assertEqual(self.selected_ids(), [])
        self.assertEqual(app.trace_current().id, 0)
        self.assertEqual(app.mode, app.Mode.TRACEBACK)
        app.traceback_forward()
        self.assertEqual(app.mode, app.Mode.IDLE)

    def test_history_order_survives_trail_trimming_and_new_draw_sessions(self):
        app.start_drawing((20, 20))
        for index in range(16):
            app.update_drawing((app.WIDTH - 20 if index % 2 else 20, 20))
        self.select_files(3)
        app.finish_drawing()

        app.start_drawing((20, 20))
        self.select_files(1)

        self.assertEqual(self.selected_ids(), [3, 1])
        app.traceback_back()
        self.assertEqual(app.trace_current().id, 1)
        app.traceback_back()
        self.assertEqual(app.trace_current().id, 3)

    def test_reselected_object_appears_at_its_latest_selection(self):
        self.select_files(1, 2, 3)
        app.deselect(app.objects[2])
        self.select_files(2, 1)

        self.assertEqual(self.selected_ids(), [1, 3, 2])
        app.traceback_back()
        self.assertEqual(app.trace_current().id, 2)
        app.traceback_back()
        self.assertEqual(app.trace_current().id, 3)

    def test_mouse_movement_during_traceback_does_not_draw_or_select(self):
        self.start_with_selection(0)
        app.traceback_back()
        path_before = list(app.path_points)
        history_before = list(app.selection_history)
        saved_position = app.last_pos

        app.update_drawing(app.objects[7].rect.center)

        self.assertEqual(app.path_points, path_before)
        self.assertEqual(app.selection_history, history_before)
        self.assertEqual(app.last_pos, saved_position)
        self.assertEqual(self.selected_ids(), [0])
        self.assertEqual(app.mode, app.Mode.TRACEBACK)

    def test_return_restores_saved_position_and_keeps_corrections(self):
        self.start_with_selection(0, 1, 2)
        saved_position = (app.WIDTH - 40, 40)
        app.update_drawing(saved_position)
        self.mouse_pos = saved_position
        app.traceback_back(steps=2)
        app.traceback_deselect()
        self.mouse_pos = (0, app.HEIGHT - 1)
        app.update_drawing(self.mouse_pos)

        app.traceback_forward()

        self.assertEqual(app.last_pos, saved_position)
        self.assertEqual(self.mouse_pos, saved_position)
        pygame.mouse.set_pos.assert_any_call(saved_position)
        self.assertEqual(app.mode, app.Mode.DRAWING)
        self.assertIsNone(app.trace_current())
        self.assertTrue(self.cursor_visible)
        self.assertEqual(self.selected_ids(), [0, 2])

        app.update_drawing((saved_position[0] + 10, saved_position[1]))
        self.assertEqual(self.selected_ids(), [0, 2])

    def test_return_from_idle_stays_idle_even_with_alt_held(self):
        self.start_with_selection(0)
        app.finish_drawing()
        app.traceback_back()
        self.mods = pygame.KMOD_ALT

        app.traceback_forward()
        app.update_drawing(app.objects[1].rect.center)

        self.assertEqual(app.mode, app.Mode.IDLE)
        self.assertEqual(self.selected_ids(), [0])
        self.assertTrue(self.cursor_visible)

    def test_resumed_drawing_uses_current_alt_state(self):
        for initial_alt, return_alt in ((False, False), (False, True),
                                        (True, False), (True, True)):
            with self.subTest(initial_alt=initial_alt, return_alt=return_alt):
                app.reset_all()
                self.mods = pygame.KMOD_ALT if initial_alt else 0
                self.start_with_selection(0)
                app.update_drawing((30, 20))
                self.mouse_pos = app.last_pos
                app.traceback_back()
                self.mods = pygame.KMOD_ALT if return_alt else 0

                app.traceback_forward()

                expected = app.Mode.SKIP if return_alt else app.Mode.DRAWING
                self.assertEqual(app.mode, expected)
                self.assertTrue(self.cursor_visible)

    def test_reset_clears_traceback_and_allows_a_new_session(self):
        self.start_with_selection(0)
        app.traceback_back()
        app.traceback_deselect()

        app.reset_all()

        self.assertEqual(app.mode, app.Mode.IDLE)
        self.assertEqual(self.selected_ids(), [])
        self.assertEqual(app.selection_history, [])
        self.assertEqual(app.path_points, [])
        self.assertIsNone(app.trace_current())
        self.assertTrue(self.cursor_visible)

        app.traceback_forward()
        self.assertEqual(app.mode, app.Mode.IDLE)
        self.select_files(2)
        app.traceback_back()
        self.assertEqual(app.trace_current().id, 2)

    def test_new_drawing_exits_traceback_and_discards_saved_return(self):
        self.start_with_selection(0)
        app.traceback_back()
        new_position = (60, 30)

        app.start_drawing(new_position)
        app.traceback_forward()

        self.assertEqual(app.mode, app.Mode.DRAWING)
        self.assertEqual(app.last_pos, new_position)
        self.assertIsNone(app.trace_current())
        self.assertTrue(self.cursor_visible)

        self.select_files(1)
        app.traceback_back()
        self.assertEqual(app.trace_current().id, 1)

    def test_main_loop_returns_without_sweeping_stale_mouse_motion(self):
        for return_event in (
            pygame.event.Event(pygame.MOUSEWHEEL, y=1),
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE),
        ):
            with self.subTest(return_event=return_event):
                app.reset_all()
                app.event_log.clear()
                saved_position = (102, 60)
                frames = [
                    [
                        pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(20, 20)),
                        pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(20, 20)),
                        pygame.event.Event(pygame.MOUSEMOTION, pos=(20, 149)),
                        pygame.event.Event(pygame.MOUSEMOTION, pos=(102, 149)),
                        pygame.event.Event(pygame.MOUSEMOTION, pos=saved_position),
                    ],
                    [pygame.event.Event(pygame.MOUSEWHEEL, y=-1)],
                    [
                        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE),
                        return_event,
                        pygame.event.Event(pygame.MOUSEMOTION, pos=(998, 149)),
                    ],
                    [
                        pygame.event.Event(pygame.MOUSEMOTION, pos=saved_position),
                        pygame.event.Event(pygame.MOUSEMOTION, pos=(110, 60)),
                        pygame.event.Event(pygame.QUIT),
                    ],
                ]
                trace_frames = []
                render_traceback = app.draw_traceback

                def render_and_record(screen):
                    if app.mode == app.Mode.TRACEBACK:
                        trace_frames.append(app.trace_current().id)
                        self.assertFalse(self.cursor_visible)
                    render_traceback(screen)

                with (
                    mock.patch.object(pygame.event, "get", side_effect=frames),
                    mock.patch.object(pygame.time, "get_ticks", side_effect=(1000, 1100)),
                    mock.patch.object(pygame, "quit"),
                    mock.patch.object(app, "draw_traceback", side_effect=render_and_record),
                ):
                    app.main()

                self.assertEqual(trace_frames, [0])
                self.assertEqual(self.selected_ids(), [])
                self.assertEqual(app.mode, app.Mode.DRAWING)
                self.assertEqual(app.last_pos, (110, 60))
                self.assertEqual(self.mouse_pos, saved_position)
                self.assertTrue(self.cursor_visible)
                self.assertEqual(
                    [e["obj"] for e in app.event_log if e["event"] == "select"], [0]
                )


if __name__ == "__main__":
    unittest.main()

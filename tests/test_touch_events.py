"""Replay evdev packets through the guided test with no display or input device."""

import io
import json
import os
import runpy
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import MagicMock, patch


SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "target" / "test_xpt2046.py"
REPORT = (0, 0, 0)
DROPPED = (0, 3, 0)
DOWN = (1, 330, 1)
UP = (1, 330, 0)


def tap(x, y):
    return [DOWN, (3, 0, x), (3, 1, y), REPORT, UP, REPORT]


class TouchEventTests(unittest.TestCase):
    def setUp(self):
        with patch.dict(sys.modules, {"PIL": MagicMock()}):
            self.capture = runpy.run_path(str(SCRIPT))["capture_touch"]
        self.env = self.capture.__globals__
        self.reader = MagicMock()
        self.select = MagicMock(return_value=([7], [], []))
        self.env["os"] = MagicMock(read=self.reader)
        self.env["select"] = MagicMock(select=self.select)
        self.env["time"] = MagicMock()
        self.env["time"].monotonic.return_value = 0
        self.stderr = io.StringIO()
        redirect = redirect_stderr(self.stderr)
        redirect.__enter__()
        self.addCleanup(redirect.__exit__, None, None, None)

    def packet(self, events):
        return b"".join(self.env["INPUT_EVENT"].pack(0, 0, *event) for event in events)

    def feed(self, *chunks):
        self.reader.side_effect = [self.packet(chunk) for chunk in chunks]

    def test_normal_press_across_reads_uses_last_position_and_pressure(self):
        self.feed([DOWN, (3, 0, 4), (3, 1, 7), REPORT],
                  [(3, 0, 9), (3, 24, 80), REPORT, UP], [REPORT])
        self.assertEqual(self.capture(7), {"event_x": 9, "event_y": 7, "pressure": 80})

    def test_drop_cannot_join_coordinates_or_keep_pressure(self):
        self.feed([DOWN, (3, 0, 320), (3, 24, 500), REPORT, DROPPED, REPORT,
                   (3, 1, 420), UP, REPORT] + tap(12, 13))
        self.assertEqual(self.capture(7), {"event_x": 12, "event_y": 13})
        self.assertIn("SYN_DROPPED", self.stderr.getvalue())

    def test_waits_for_report_and_a_fresh_down_after_repeated_loss(self):
        self.feed([DROPPED, DOWN, (3, 0, 10)], [(3, 1, 20), UP, REPORT],
                  [DOWN, (3, 0, 100), (3, 1, 200), REPORT, UP, DROPPED],
                  [DROPPED, REPORT, (3, 0, 10), (3, 1, 20), UP, REPORT] + tap(30, 40))
        self.assertEqual(self.capture(7), {"event_x": 30, "event_y": 40})

    def test_incomplete_presses_do_not_combine(self):
        self.feed([DOWN, (3, 0, 1), REPORT, UP, REPORT,
                   DOWN, (3, 1, 2), REPORT, UP, REPORT] + tap(3, 4))
        self.assertEqual(self.capture(7), {"event_x": 3, "event_y": 4})

    def test_retry_uses_kernel_state_for_an_unchanged_axis(self):
        self.feed([DOWN, (3, 0, 320), DROPPED, REPORT, UP, REPORT],
                  [DOWN, (3, 1, 421), REPORT], [UP, REPORT])
        self.env["read_abs_info"] = MagicMock(return_value={"value": 319})
        self.select.side_effect = lambda r, w, e, t: (r if t else [], [], [])
        self.assertEqual(self.capture(7), {"event_x": 319, "event_y": 421})
        self.env["read_abs_info"].assert_called_once_with(7, 0)

    def test_stationary_tap_with_both_axes_unchanged(self):
        self.feed([DOWN, REPORT, UP, REPORT])
        self.env["read_abs_info"] = MagicMock(side_effect=[{"value": 13}, {"value": 21}])
        self.select.side_effect = lambda r, w, e, t: (r if t else [], [], [])
        self.assertEqual(self.capture(7), {"event_x": 13, "event_y": 21})

    def test_snapshot_cannot_take_an_axis_from_a_later_queued_tap(self):
        self.feed([DOWN, (3, 0, 1), REPORT, UP, REPORT], tap(3, 4))
        self.env["read_abs_info"] = MagicMock(return_value={"value": 4})
        # select() also reports readable after the ioctl, so the state is ahead.
        self.assertEqual(self.capture(7), {"event_x": 3, "event_y": 4})

    def test_retries_do_not_extend_timeout(self):
        self.feed([DROPPED, REPORT], [DROPPED, REPORT])
        self.env["time"].monotonic.side_effect = [0, 0, 0.9, 1.1]
        with self.assertRaises(TimeoutError):
            self.capture(7, timeout=1)
        self.assertLessEqual(self.select.call_args.args[3], 0.11)

    def test_eof_and_truncated_reads_abort(self):
        for chunk in (b"", self.packet(tap(30, 60)) + b"x"):
            with self.subTest(size=len(chunk)):
                self.reader.side_effect = [chunk]
                with self.assertRaises(OSError):
                    self.capture(7)

    def test_loss_on_read_boundary_with_real_pipe(self):
        with patch.dict(sys.modules, {"PIL": MagicMock()}):
            capture = runpy.run_path(str(SCRIPT))["capture_touch"]
        read_fd, write_fd = os.pipe()
        self.addCleanup(os.close, read_fd)
        self.addCleanup(os.close, write_fd)
        # The first read ends on the drop marker at record 64.
        bad = [DOWN, (3, 0, 320)] + [REPORT] * 61 + [DROPPED]
        payload = self.packet(bad + [(3, 1, 420), UP, REPORT] + tap(80, 90))
        self.assertEqual(os.write(write_fd, payload), len(payload))
        self.assertEqual(capture(read_fd, timeout=1), {"event_x": 80, "event_y": 90})

    def run_guided(self, output):
        self.env["drain"] = MagicMock()
        self.env["load_display_module"] = MagicMock()
        self.env["read_abs_info"] = MagicMock(return_value={})
        args = [str(SCRIPT), "--event", "fake", "--output", str(output)]
        with patch.object(sys, "argv", args):
            self.env["main"]()

    def test_guided_run_retries_only_the_damaged_target(self):
        points = self.env["TARGETS"]
        chunks = [tap(x * 10, y * 10) for x, y in points]
        chunks.insert(1, [DOWN, (3, 0, 13), DROPPED, REPORT, (3, 1, 15), UP, REPORT])
        self.feed(*chunks)
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()) as log:
            output = Path(folder) / "samples.json"
            self.run_guided(output)
            result = json.loads(output.read_text())
        self.assertEqual(set(result), {"event_device", "ranges", "samples", "calibration"})
        self.assertEqual(log.getvalue().count("CAPTURED "), len(points))
        self.assertEqual([(s["event_x"], s["event_y"]) for s in result["samples"]],
                         [(x * 10, y * 10) for x, y in points])

    def test_disconnect_does_not_save_partial_run(self):
        self.feed(tap(40, 50), [])
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()) as log:
            output = Path(folder) / "samples.json"
            with self.assertRaises(OSError):
                self.run_guided(output)
            self.assertFalse(output.exists())
            self.assertNotIn("SAVED", log.getvalue())
        self.env["os"].close.assert_called_once()
        self.env["load_display_module"].return_value.ILI9341.return_value.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()

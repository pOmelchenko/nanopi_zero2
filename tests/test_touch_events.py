"""Replay evdev packets through the guided test with no display or input device."""

import io
import json
import os
import runpy
import select
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from threading import Event
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

try:
    from PIL import Image, ImageChops, ImageDraw
except ImportError:
    Image = None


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

    def run_guided(self, output, *options):
        self.env["drain"] = MagicMock()
        self.env["load_display_module"] = MagicMock()
        self.display = self.env["load_display_module"].return_value.ILI9341.return_value
        self.env["read_abs_info"] = lambda fd, axis: {
            "minimum": 0, "maximum": {0: 2390, 1: 3190, 24: 2000}[axis]}
        self.env["Image"].new.side_effect = lambda mode, size, color: SimpleNamespace(
            width=size[0], height=size[1], size=size)
        args = [str(SCRIPT), "--event", "fake", "--output", str(output), *options]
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
        self.assertIn("TARGET_BYTES 124530", log.getvalue())
        self.assertEqual(self.display.show.call_count, 2)
        self.assertEqual(self.display.show_region.call_count, 20)

    def test_miss_repeats_only_the_current_calibration_target(self):
        points = self.env["TARGETS"]
        chunks = [tap(x * 10, y * 10) for x, y in points]
        chunks.insert(2, tap(2100, 2800))
        self.feed(*chunks)
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()) as log:
            output = Path(folder) / "samples.json"
            self.run_guided(output)
            samples = json.loads(output.read_text())["samples"]
        self.assertEqual(log.getvalue().count("RETRY "), 1)
        self.assertEqual(log.getvalue().count("TARGET 3/5 "), 2)
        self.assertEqual([s["event_x"] for s in samples], [x * 10 for x, _ in points])

    def test_bad_aim_does_not_restart_the_target_timeout(self):
        self.feed(tap(2100, 2800))
        self.env["time"].sleep.side_effect = lambda _: setattr(
            self.env["time"].monotonic, "return_value", 1.1)
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()):
            output = Path(folder) / "samples.json"
            with self.assertRaises(TimeoutError):
                self.run_guided(output, "--timeout", "1")
            self.assertFalse(output.exists())

    def test_grid_scores_reverse_pass_with_forward_fit_and_keeps_misses(self):
        points = [(x, y) for y in (18, 160, 301) for x in (18, 120, 221)]
        reverse = points[::-1]
        # A 60 px error in B must be recorded, not retried or fitted away.
        reverse[4] = (180, 160)
        self.feed(*(tap(x * 10, y * 10) for x, y in points + reverse))
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()) as log:
            output = Path(folder) / "grid.json"
            self.run_guided(output, "--grid")
            result = json.loads(output.read_text())
        for key, order in (("samples", points), ("validation_samples", points[::-1])):
            self.assertEqual([(s["pixel_x"], s["pixel_y"]) for s in result[key]], order)
        self.assertEqual(result["error_A"]["max_px"], 0)
        self.assertEqual(result["error_B"]["rms_px"], 20)
        self.assertEqual(result["error_B"]["max_px"], 60)
        self.assertEqual(result["error_B"]["errors_px"][4], 60)
        self.assertIn("TARGET_BYTES 399252", log.getvalue())
        self.assertEqual(self.display.show.call_count, 2)
        self.assertEqual(self.display.show_region.call_count, 72)
        self.assertEqual(self.env["drain"].call_count, 18)
        self.assertEqual(log.getvalue().count("CAPTURED "), 18)
        self.assertNotIn("RETRY ", log.getvalue())

    def test_incomplete_reverse_pass_never_reports_success(self):
        self.feed(*(tap(x * 10, y * 10) for x, y in self.env["GRID"]), [])
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()) as log:
            output = Path(folder) / "grid.json"
            with self.assertRaises(OSError):
                self.run_guided(output, "--grid")
            self.assertFalse(output.exists())
        self.assertNotIn("SAVED", log.getvalue())
        self.assertEqual(self.display.show.call_count, 1)

    def test_early_tap_is_read_during_the_yellow_transfer(self):
        read_fd, write_fd = os.pipe()
        self.addCleanup(os.close, read_fd)
        self.addCleanup(os.close, write_fd)
        os.set_blocking(read_fd, False)
        self.env.update(os=os, select=select)
        received = Event()
        panel = MagicMock()

        def capture(*args):
            sample = self.capture(*args)
            received.set()
            return sample

        def send_region(image, left, top):
            if panel.show_region.call_count == 2:
                os.write(write_fd, self.packet(tap(120, 160)))
                self.assertTrue(received.wait(1), "tap was not read during the transfer")

        self.env["capture_touch"] = capture
        panel.show_region.side_effect = send_region
        ranges = {"x": {"minimum": 0, "maximum": 239}, "y": {"minimum": 0, "maximum": 319}}
        with redirect_stdout(io.StringIO()):
            rows, _ = self.env["collect_pass"](panel, read_fd, None, [(120, 160)], ranges, 2, "")
        self.assertEqual(rows[0]["event_x"], 120)

    @unittest.skipIf(Image is None, "Pillow is required for pixel comparisons")
    def test_clipped_markers_match_a_text_free_full_canvas(self):
        self.env.update(Image=Image, ImageDraw=ImageDraw)
        for x, y in self.env["TARGETS"] + self.env["GRID"]:
            for success, color in ((False, (255, 220, 40)), (True, (70, 255, 120))):
                with self.subTest(target=(x, y), success=success):
                    tile, (left, top) = self.env["marker"]((x, y), success)
                    self.assertGreaterEqual(left, 0)
                    self.assertGreaterEqual(top, 0)
                    self.assertLessEqual(left + tile.width, 240)
                    self.assertLessEqual(top + tile.height, 320)
                    self.assertTrue(top + tile.height <= 72 or top >= 103)
                    actual = Image.new("RGB", (240, 320), self.env["BACKGROUND"])
                    expected = actual.copy()
                    actual.paste(tile, (left, top))
                    draw = ImageDraw.Draw(expected)
                    draw.ellipse((x-16, y-16, x+16, y+16), outline=color, width=5)
                    draw.line((x-24, y, x+24, y), fill=color, width=3)
                    draw.line((x, y-24, x, y+24), fill=color, width=3)
                    draw.ellipse((x-3, y-3, x+3, y+3), fill=(255, 70, 70))
                    self.assertIsNone(ImageChops.difference(actual, expected).getbbox())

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

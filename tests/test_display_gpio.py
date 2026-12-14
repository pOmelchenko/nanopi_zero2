"""Exercise the NanoPi display guard without installing or opening board drivers."""

import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch


TARGET = Path(__file__).resolve().parents[1] / "tools" / "target"


class DisplayGpioTests(unittest.TestCase):
    def setUp(self):
        modules = {name: MagicMock() for name in ("spidev", "gpiod", "gpiod.line", "PIL")}
        drivers = patch.dict(sys.modules, modules)
        drivers.start()
        self.addCleanup(drivers.stop)
        self.spi = modules["spidev"].SpiDev
        self.request = modules["gpiod"].request_lines
        self.display = runpy.run_path(str(TARGET / "test_ili9341.py"))["ILI9341"]

    def assert_blocked(self, chip, dc, reset, line):
        with self.assertRaisesRegex(ValueError, rf"GPIO4.*{line}.*питани"):
            self.display(chip, dc, reset, 1, 0, 500_000, 0)
        self.spi.assert_not_called()
        self.request.assert_not_called()

    def test_reserved_lines_on_both_controls(self):
        for line in (19, 20, 21):
            for dc, reset in ((line, 0), (22, line)):
                with self.subTest(dc=dc, reset=reset):
                    self.assert_blocked("/dev/gpiochip4", dc, reset, line)

    def test_chip_alias(self):
        with tempfile.TemporaryDirectory() as folder:
            alias = Path(folder) / "panel-gpio"
            alias.symlink_to(Path(folder) / "gpiochip4")
            self.assert_blocked(str(alias), 22, 21, 21)

    def test_controller_identity_survives_renumbering(self):
        node = Path("/dev/gpiochip2")
        for controller in ("ffb20000.gpio", "ffaf0000.gpio"):
            sysdev = Path("/sys/devices/platform") / controller / node.name
            with self.subTest(controller=controller), patch.object(
                Path, "resolve", side_effect=[node, sysdev]
            ), patch.object(Path, "stat", return_value=SimpleNamespace(st_rdev=1)):
                if controller == "ffb20000.gpio":
                    self.assert_blocked(str(node), 19, 0, 19)
                else:
                    self.display(str(node), 19, 0, 0, 0, 500_000, 0).close()
                    self.request.assert_called_once()

    def test_unknown_controller_fails_closed_for_sensitive_offset(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError, "RESET=19"):
                self.display(str(Path(folder) / "missing"), 22, 19, 1, 0, 500_000, 0)
        self.spi.assert_not_called()
        self.request.assert_not_called()

    def test_guided_touch_uses_the_same_guard(self):
        guided = runpy.run_path(str(TARGET / "test_xpt2046.py"))
        with patch.object(sys, "argv", ["test_xpt2046.py", "--event", "unused", "--dc", "20"]):
            with self.assertRaisesRegex(ValueError, "GPIO4.*20"):
                guided["main"]()
        self.spi.assert_not_called()
        self.request.assert_not_called()

    def test_standard_controls_on_both_buses(self):
        for bus in (0, 1):
            with self.subTest(bus=bus):
                panel = self.display("/dev/gpiochip4", 22, 0, bus, 0, 500_000, 0)
                self.spi.return_value.open.assert_called_with(bus, 0)
                self.assertEqual(set(self.request.call_args.kwargs["config"]), {0, 22})
                panel.close()


if __name__ == "__main__":
    unittest.main()

"""Run the #27 installer against temporary files only, without sudo or Linux."""

import contextlib
import importlib.util
import io
import os
from pathlib import Path
import stat
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch


TARGET = Path(__file__).resolve().parents[1] / "tools/target"


def load_guard():
    spec = importlib.util.spec_from_file_location("guard", TARGET / "spi1_resource.py")
    guard = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard)
    return guard


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.root = Path(self.stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.stack.enter_context(contextlib.redirect_stderr(io.StringIO()))
        g = self.g = load_guard()
        g.ETC, g.PROC, g.SYS, g.DEV = (self.root / p for p in ("etc", "proc", "sys", "dev"))
        g.MODULE = g.ETC / "modules-load.d/nanopi-xpt2046.conf"
        g.MODULE.parent.mkdir(parents=True)
        g.DEV.mkdir()
        (g.SYS / "block").mkdir(parents=True)
        self.work = self.root / "work"
        self.kernel = SimpleNamespace(release="6.1.141", version="#27 SMP")
        self.mock(g.os, "uname", return_value=self.kernel)
        self.mock(g.os, "sync")
        self.flush = self.mock(g.fcntl, "ioctl")
        self.commands = self.mock(g, "subprocess").run
        self.mock(g, "secure_dir", side_effect=self.directory)
        self.mock(g.stat, "S_ISBLK", return_value=True)
        self.put(g.ETC / "friendlyelec-release", "NanoPi-Zero2")
        self.put(g.ETC / "os-release", "ID=ubuntu\nVERSION_CODENAME=noble\n")
        self.dt = g.PROC / "device-tree"
        self.put(self.dt / "model", "FriendlyElec NanoPi Zero2\0")
        self.put(self.dt / "compatible", "friendlyelec,nanopi-zero2\0rockchip,rk3528a\0")
        self.spi = self.dt / "spi@ff9d0000"
        self.put(self.spi / "status", "disabled\0")
        self.put(g.PROC / "swaps", "Filename Type Size Used Priority\n")
        self.put(g.PROC / "self/mountinfo", "1 0 7:0 / / rw - overlay overlay rw,upperdir=/data/root")
        self.inventory = self.mock(g, "inventory")
        self.builder = self.mock(g, "build", side_effect=self.build)
        self.media("emmc", 1024 * 1024)

    def mock(self, obj, key, **kwargs):
        return self.stack.enter_context(patch.object(obj, key, **kwargs))

    @staticmethod
    def put(path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def directory(self, path, create=True):
        self.assertIn(self.root, path.parents)
        if create:
            path.mkdir(exist_ok=True)
        self.assertTrue(path.is_dir())

    def media(self, medium, size):
        g = self.g
        name, kind, controller = g.MEDIA[medium]
        self.put(g.PROC / "cmdline", f"storagemedia={medium} root=/dev/{name}p8 data=/dev/{name}p9")
        for old in (g.SYS / "fs/ext4").glob("mmcblk*p[89]"):
            old.rmdir()
        for suffix in ("p8", "p9"):
            (g.SYS / "fs/ext4" / (name + suffix)).mkdir(parents=True, exist_ok=True)
        disk = g.SYS / controller / name
        link = g.SYS / "block" / name
        if not link.is_symlink():
            link.symlink_to(disk)
        self.put(disk / "device/type", kind)
        self.put(disk / "device/cid", "1" * 32)
        self.put(disk / "diskseq", "10")
        self.part = disk / (name + "p4")
        for attr, value in (("dev", "0:0"), ("start", "40960"), ("size", "32768"), ("partition", "4")):
            self.put(self.part / attr, value)
        (self.part / "holders").mkdir(exist_ok=True)
        self.row = dict(name=self.part.name, pkname=name, type="part", partlabel="resource",
                        size=size, mountpoints=[None], ro=False)
        self.inventory.return_value = [self.row]
        g.SIZE = size
        self.original = b"S" * size
        self.display = b"D" * size
        self.touch = b"T" * size
        g.STOCK, g.DISPLAY, g.TOUCH = map(g.digest, (self.original, self.display, self.touch))
        self.dev = g.DEV / self.part.name
        self.dev.write_bytes(self.original)

    def build(self, folder, touch):
        self.assertEqual((folder / "resource.img.original").read_bytes(), self.original)
        image = folder / ("resource.img.spi-touch" if touch else "resource.img.spi")
        image.write_bytes(self.touch if touch else self.display)

    def ready(self):
        self.dev.write_bytes(self.touch)
        self.put(self.spi / "status", "okay\0")
        (self.spi / "touchscreen@1").mkdir()
        self.mock(Path, "is_char_device", return_value=True)

    def execute(self, *args):
        self.g.run(self.g.parse_args(["--work-dir", str(self.work), *args]))

    def install(self, *args):
        self.execute("--install", "--media", "emmc", *args)

    def saved(self):
        only, = (self.work / "backups").iterdir()
        return only

    def test_usage_and_invalid_combinations(self):
        result = subprocess.run(["bash", str(TARGET / "enable_spi1.sh"), "--help"],
                                capture_output=True, check=True)
        self.assertIn(b"--check", result.stdout)
        for args in ("--install", "--inst --media sd", "--build --install --media sd",
                     "--check --reboot", "--rollback spi-test", "--install --media sd --rollback ../a",
                     "--install --media sd --rollback spi-test --touch"):
            with self.subTest(args=args), self.assertRaises(SystemExit):
                self.g.parse_args(args.split())
        self.builder.assert_not_called()

    def test_check_default_and_enabled_touch_do_not_write(self):
        self.ready()
        self.g.MODULE.write_bytes(b"other\n")
        before = self.g.MODULE.stat().st_mtime_ns
        for args in ([], ["--touch"], ["--check", "--touch"], ["--build", "--touch"]):
            self.execute(*args)
            if "--build" not in args:
                self.assertFalse(self.work.exists())
        self.assertEqual(before, self.g.MODULE.stat().st_mtime_ns)
        self.assertEqual(self.g.MODULE.read_bytes(), b"other\n")
        self.assertEqual(self.dev.read_bytes(), self.touch)
        self.builder.assert_not_called()
        self.flush.assert_not_called()
        self.commands.assert_not_called()

    def test_build_only(self):
        self.execute("--build", "--touch")
        self.builder.assert_called_once()
        self.assertFalse((self.work / "backups").exists())
        self.assertEqual(self.dev.read_bytes(), self.original)
        self.assertFalse(self.g.MODULE.exists())
        self.commands.assert_not_called()
        self.flush.assert_not_called()

    def test_sd_installs_display_and_leaves_other_device_and_module_alone(self):
        other = self.dev
        self.media("sd", self.g.SIZE)
        self.g.MODULE.write_bytes(b"custom")
        self.execute("--install", "--media", "sd")
        self.assertEqual(other.read_bytes(), self.original)
        self.assertEqual(self.dev.read_bytes(), self.display)
        self.assertEqual(self.g.MODULE.read_bytes(), b"custom")
        self.assertEqual((self.saved() / "resource.img").read_bytes(), self.original)
        self.commands.assert_not_called()

    def test_full_partition_install_restore_and_reboot_order(self):
        self.media("emmc", 16 * 1024 * 1024)
        cfg = self.g.MODULE
        cfg.write_bytes(b"# keep\nother")
        cfg.chmod(0o640)
        before = self.g.module_state()

        def reboot(cmd, check):
            self.assertTrue(check)
            self.assertEqual(cmd, ["systemctl", "reboot"])
            self.assertEqual(self.dev.read_bytes(), self.touch)
            self.assertEqual(cfg.read_bytes(), b"# keep\nother\nads7846\n")
            self.assertEqual(stat.S_IMODE(cfg.stat().st_mode), 0o640)
            self.flush.assert_called_once()

        self.commands.side_effect = reboot
        self.install("--touch", "--reboot")
        self.commands.assert_called_once()
        self.ready()
        self.install("--touch", "--reboot")
        self.commands.assert_called_once()
        self.builder.assert_called_once()
        self.install("--rollback", self.saved().name)
        self.assertEqual(self.g.module_state(), before)
        self.assertEqual(self.dev.read_bytes(), self.original)
        self.assertEqual(self.flush.call_count, 2)

    def test_autoload_only_and_restore_absence(self):
        self.ready()
        self.install("--touch")
        self.assertEqual(self.g.MODULE.read_bytes(), b"ads7846\n")
        self.install("--rollback", self.saved().name)
        self.assertFalse(self.g.MODULE.exists())
        self.builder.assert_not_called()
        self.flush.assert_not_called()

    def test_restore_when_spi_driver_failed_to_load(self):
        self.install("--touch")
        self.put(self.spi / "status", "okay\0")
        (self.spi / "touchscreen@1").mkdir()
        with self.assertRaisesRegex(ValueError, "spidev1.0"):
            self.install("--touch")
        self.install("--rollback", self.saved().name)
        self.assertEqual(self.dev.read_bytes(), self.original)
        self.assertFalse(self.g.MODULE.exists())

    def test_rollback_before_reboot(self):
        self.install("--touch")
        self.install("--rollback", self.saved().name)
        self.assertFalse(self.g.MODULE.exists())
        self.assertEqual(self.dev.read_bytes(), self.original)

    def test_unsupported_kernel_or_model_stops_before_build(self):
        self.kernel.version = "#61 SMP"
        with self.assertRaisesRegex(ValueError, "#27"):
            self.install()
        self.kernel.version = "#27 SMP"
        self.put(self.dt / "model", "another board")
        with self.assertRaisesRegex(ValueError, "NanoPi"):
            self.install()
        self.builder.assert_not_called()
        self.assertFalse(self.work.exists())

    def test_inconsistent_media_or_busy_partition_blocks_install(self):
        g = self.g
        disk = self.part.parent
        for path, invalid in ((g.PROC / "cmdline", "storagemedia=sd root=/dev/mmcblk2p8 data=/dev/mmcblk2p9"),
                              (g.PROC / "cmdline", "storagemedia=emmc root=/dev/mmcblk0p8 data=/dev/mmcblk2p9"),
                              (g.PROC / "cmdline", (g.PROC / "cmdline").read_text() + " storagemedia=sd"),
                              (g.PROC / "self/mountinfo", "10 0 0:0 / /mnt rw"),
                              (g.PROC / "swaps", f"header\n{self.dev} partition 0 0 0"),
                              (disk / "device/type", "SD"), (disk / "device/cid", "0" * 32),
                              (self.part / "size", "32767"), (self.part / "start", "2048"),
                              (self.part / "dev", "1:2"), (self.part / "partition", "5")):
            original = path.read_text()
            path.write_text(invalid)
            with self.subTest(path=path, invalid=invalid), self.assertRaises(ValueError):
                self.install()
            path.write_text(original)
        for invalid in ({"ro": True}, {"name": "mmcblk0p4"}, {"pkname": "mmcblk0"},
                        {"type": "disk"}, {"mountpoints": ["/mnt"]}, {"size": 0}, {"partlabel": "kernel"}):
            self.inventory.return_value = [dict(self.row, **invalid)]
            with self.subTest(row=invalid), self.assertRaises(ValueError):
                self.install()
        self.inventory.return_value = [self.row, dict(self.row, name="mmcblk0p4")]
        with self.assertRaisesRegex(ValueError, "ровно один"):
            self.install()
        self.inventory.return_value = [self.row]
        (self.part / "holders/dm-0").touch()
        with self.assertRaisesRegex(ValueError, "занят"):
            self.install()
        self.builder.assert_not_called()
        self.assertFalse(self.work.exists())
        self.flush.assert_not_called()

    def test_unverified_source_and_wrong_size_never_reach_builder(self):
        for data in (b"?", self.display, b"?" * self.g.SIZE):
            self.dev.write_bytes(data)
            with self.assertRaises(ValueError):
                self.install()
        self.builder.assert_not_called()

    def test_change_during_build_or_before_write(self):
        for change in ("cid", "diskseq", "partition", "module", "original", "image"):
            def changed(folder, touch):
                self.build(folder, touch)
                if change == "cid":
                    self.put(self.part.parent / "device/cid", "2" * 32)
                elif change == "diskseq":
                    self.put(self.part.parent / "diskseq", "20")
                elif change == "partition":
                    self.dev.write_bytes(self.display)
                elif change == "module":
                    self.g.MODULE.write_bytes(b"edited")
                else:
                    file = "resource.img.original" if change == "original" else "resource.img.spi-touch"
                    (folder / file).write_bytes(self.display)

            self.media("emmc", self.g.SIZE)
            self.builder.side_effect = changed
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.install("--touch", "--reboot")
            self.assertEqual(self.dev.read_bytes(), self.display if change == "partition" else self.original)
        self.flush.assert_not_called()
        self.commands.assert_not_called()

    def test_symlink_autoload_is_rejected(self):
        self.g.MODULE.symlink_to(self.dev)
        with self.assertRaises(ValueError):
            self.install("--touch")
        self.builder.assert_not_called()
        self.assertEqual(self.dev.read_bytes(), self.original)

    def test_backup_failure_prevents_writes(self):
        save = self.g.save_file

        def fail_backup(path, data):
            if path.name == "resource.img":
                raise OSError("full")
            save(path, data)

        self.mock(self.g, "save_file", side_effect=fail_backup)
        with self.assertRaisesRegex(OSError, "full"):
            self.install("--touch", "--reboot")
        self.flush.assert_not_called()
        self.commands.assert_not_called()
        self.assertEqual(self.dev.read_bytes(), self.original)

    def test_corrupted_copy_metadata_or_wrong_card_blocks_rollback(self):
        self.install("--touch")
        self.ready()
        backup = self.saved()
        for path in (backup / "resource.img", backup / "state.json", self.g.MODULE,
                     self.part.parent / "device/cid"):
            original = path.read_bytes()
            path.write_bytes(b"2" * 32)
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.install("--rollback", backup.name, "--reboot")
            path.write_bytes(original)
        self.assertEqual(self.dev.read_bytes(), self.touch)
        self.flush.assert_called_once()
        self.commands.assert_not_called()

    def test_short_write_and_last_byte_readback_error_prevent_reboot(self):
        with patch.object(self.g.os, "pwrite", return_value=self.g.SIZE - 1):
            with self.assertRaisesRegex(ValueError, "Неполная запись"):
                self.install("--touch", "--reboot")

        def corrupt(fd, request):
            os.pwrite(fd, b"!", self.g.SIZE - 1)

        self.flush.side_effect = corrupt
        with self.assertRaisesRegex(ValueError, "не совпало"):
            self.install("--touch", "--reboot")
        self.assertFalse(self.g.MODULE.exists())
        self.commands.assert_not_called()

    def test_device_changed_after_exclusive_open(self):
        real_identify = self.g.identify
        attempts = 0

        def identify(media):
            nonlocal attempts
            attempts += 1
            if attempts == 3:
                self.put(self.part.parent / "diskseq", "11")
            return real_identify(media)

        self.mock(self.g, "identify", side_effect=identify)
        with self.assertRaisesRegex(ValueError, "перед записью"):
            self.install("--reboot")
        self.assertEqual(self.dev.read_bytes(), self.original)
        self.flush.assert_not_called()
        self.commands.assert_not_called()

    def test_wrong_active_root_and_second_mounted_system(self):
        ext4 = self.g.SYS / "fs/ext4/mmcblk0p8"
        ext4.mkdir()
        with self.assertRaisesRegex(ValueError, "ext4"):
            self.install()
        ext4.rmdir()
        self.put(self.g.PROC / "self/mountinfo", "1 0 7:0 / / rw - ext4 /dev/mmcblk0p8 rw")
        with self.assertRaisesRegex(ValueError, "Корень"):
            self.install()
        self.builder.assert_not_called()

    def test_rollback_write_failure_keeps_module_and_blocks_reboot(self):
        self.install("--touch")
        self.ready()
        backup = self.saved()
        with patch.object(self.g.os, "pwrite", side_effect=OSError("I/O")):
            with self.assertRaisesRegex(OSError, "I/O"):
                self.install("--rollback", backup.name, "--reboot")
        self.commands.assert_not_called()
        self.assertEqual(self.dev.read_bytes(), self.touch)
        self.assertEqual(self.g.MODULE.read_bytes(), b"ads7846\n")
        self.assertEqual((backup / "resource.img").read_bytes(), self.original)

    def test_rejects_regular_file_and_exclusive_open_failure(self):
        self.g.stat.S_ISBLK.return_value = False
        with self.assertRaisesRegex(ValueError, "Подмена"):
            self.install()
        with patch.object(self.g.os, "open", side_effect=OSError("busy")) as opened:
            with self.assertRaisesRegex(OSError, "busy"):
                self.install()
            opened.assert_called_once_with(self.dev, os.O_RDONLY | os.O_EXCL | os.O_NOFOLLOW)
        self.builder.assert_not_called()

    def test_display_only_cannot_be_upgraded_in_place(self):
        self.put(self.spi / "status", "okay\0")
        self.mock(Path, "is_char_device", return_value=True)
        self.dev.write_bytes(self.display)
        with self.assertRaisesRegex(ValueError, "заводской"):
            self.install("--touch")
        self.execute("--install", "--media", "emmc", "--reboot")
        self.assertFalse(self.work.exists())
        self.builder.assert_not_called()
        self.commands.assert_not_called()

    def test_bash_emits_the_pinned_patches(self):
        for flag, variant in (("0", ""), ("1", "-touch")):
            filename = f"official-friendlyelec-spi1{variant}.patch"
            generated = self.root / filename
            subprocess.run(["bash", "-ec",
                            'source "$1"; touch_enabled=$2; patch_file=$3; write_patch',
                            "test", str(TARGET / "enable_spi1.sh"), flag, str(generated)], check=True)
            expected = TARGET.parent / "dependencies/friendlyelec-kernel" / filename
            self.assertEqual(generated.read_bytes(), expected.read_bytes())

    def test_missing_module_directory_stops_before_writing(self):
        self.g.MODULE.parent.rmdir()
        with self.assertRaises(FileNotFoundError):
            self.install("--touch", "--reboot")
        self.flush.assert_not_called()
        self.assertEqual(self.dev.read_bytes(), self.original)
        self.commands.assert_not_called()

    def test_module_failure_preserves_backup_and_allows_rollback(self):
        with patch.object(self.g.os, "replace", side_effect=OSError("read-only")):
            with self.assertRaises(OSError):
                self.install("--touch", "--reboot")
        self.commands.assert_not_called()
        self.assertFalse(self.g.MODULE.exists())
        self.install("--rollback", self.saved().name)
        self.assertEqual(self.dev.read_bytes(), self.original)


if __name__ == "__main__":
    unittest.main()

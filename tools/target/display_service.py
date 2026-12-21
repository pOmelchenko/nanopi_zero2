#!/usr/bin/python3
"""Boot check for the Armbian NanoPi Zero2 portrait display fixture."""

import os
import signal
import socket
import stat
import sys
from contextlib import closing
from pathlib import Path


def check_device(name, syspath):
    node = Path("/dev") / name
    info = node.lstat()
    if not stat.S_ISCHR(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o077:
        raise RuntimeError(f"expected a root-only character device: {node}")
    dev = f"{os.major(info.st_rdev)}:{os.minor(info.st_rdev)}"
    if (Path("/sys/dev/char") / dev).resolve(strict=True) != Path(syspath):
        raise RuntimeError(f"unexpected hardware path for {node}")


def check_fixture():
    models = Path("/proc/device-tree/compatible").read_bytes().split(b"\0")
    if b"friendlyarm,nanopi-zero2" not in models:
        raise RuntimeError("expected NanoPi Zero2")
    check_device("gpiochip4", "/sys/devices/platform/pinctrl/ffb20000.gpio/gpiochip4")
    check_device("spidev0.0", "/sys/devices/platform/soc/ff9d0000.spi/"
                 "spi_master/spi0/spi0.0/spidev/spidev0.0")


def service_id():
    # systemd owns the parent /run. Minimal Armbian lacks libnss-systemd.
    directory = Path("/run/nanopi-display").lstat()
    uid = directory.st_uid
    if (not stat.S_ISDIR(directory.st_mode) or stat.S_IMODE(directory.st_mode) != 0o700
            or not 61184 <= uid <= 65519 or directory.st_gid != uid):
        raise RuntimeError("expected a private systemd DynamicUser runtime directory")
    return uid


def drop_privileges(uid):
    os.setgroups([])
    os.setresgid(uid, uid, uid)
    os.setresuid(uid, uid, uid)
    status = dict(line.split(":", 1) for line in Path("/proc/self/status").read_text().splitlines())
    if (os.getresuid() != (uid,) * 3 or os.getresgid() != (uid,) * 3 or os.getgroups()
            or int(status["NoNewPrivs"]) != 1
            or any(int(status[key], 16) for key in ("CapEff", "CapPrm", "CapInh", "CapAmb"))):
        raise RuntimeError("unexpected credentials after dropping privileges")
    # libgpiod must close the bank handle once the two lines are requested.
    for fd in Path("/proc/self/fd").iterdir():
        try:
            target = os.readlink(fd)
        except FileNotFoundError:
            continue
        if target.startswith("/dev/gpiochip"):
            raise RuntimeError("GPIO bank handle retained")


def main():
    notify = os.environ["NOTIFY_SOCKET"]
    uid = service_id()
    check_fixture()
    # -I omits the script directory. Import only from the root-owned installation.
    sys.path.insert(0, "/usr/local/lib/nanopi-display")
    from test_ili9341 import DEFAULT_DC, ILI9341, make_test_pattern

    with closing(ILI9341("/dev/gpiochip4", DEFAULT_DC, 0, 0, 0, 500_000, 0)) as display:
        drop_privileges(uid)
        display.initialize()
        display.show(make_test_pattern(display.width, display.height))
        print(f"ILI9341 OK uid={uid} bus=0 cs=0 hz=500000 dc={display.dc} reset=0")
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sock:
            address = "\0" + notify[1:] if notify.startswith("@") else notify
            sock.sendto(b"READY=1\nSTATUS=ILI9341 frame sent", address)
        # Keep the two lines and SPI handle until systemd stops the unit.
        signal.pause()


if __name__ == "__main__":
    main()

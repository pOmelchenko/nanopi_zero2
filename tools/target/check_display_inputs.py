#!/usr/bin/python3
"""One-shot, read-only FPC14 and touch check, independent of the display unit."""

import fcntl
import os
import select
import stat
import struct
import subprocess
import sys
import time
from pathlib import Path

# Logical name, sysfs input name, platform parent and evdev key code on this fixture.
DEVICES = {
    "button": ("NanoPi Zero2 header button", "/sys/devices/platform/gpio-keys-header", 148),
    "touch": ("ADS7846 Touchscreen",
              "/sys/devices/platform/soc/ff9d0000.spi/spi_master/spi0/spi0.1", 330),
}
EVENT = struct.Struct("@llHHi")
EV_SYN, EV_KEY, SYN_DROPPED = 0, 1, 3


def find_device(label):
    name, parent, _ = DEVICES[label]
    matches = [
        entry for entry in Path("/sys/class/input").glob("event*")
        if (entry / "device/name").read_text().strip() == name
    ]
    if len(matches) != 1 or matches[0].resolve(strict=True).parents[2] != Path(parent):
        raise RuntimeError(f"expected exactly one {name} on {parent}")
    entry = matches[0]
    node = Path("/dev/input") / entry.name
    info = node.lstat()
    dev = f"{os.major(info.st_rdev)}:{os.minor(info.st_rdev)}"
    if not stat.S_ISCHR(info.st_mode) or (entry / "dev").read_text().strip() != dev:
        raise RuntimeError(f"unexpected node for {label}")
    return node


def launch():
    # The manager opens these two files and passes them to an isolated reader.
    command = [
        "/usr/bin/systemd-run", "--collect", "--unit=nanopi-input-check",
        "-p", "DynamicUser=yes", "-p", "User=np10-input",
        "-p", "CapabilityBoundingSet=", "-p", "DevicePolicy=closed",
        "-p", "NoNewPrivileges=yes", "-p", "ProtectHome=yes",
        "-p", "PrivateNetwork=yes", "-p", "RuntimeMaxSec=620",
    ]
    for label in DEVICES:
        node = find_device(label)
        command.extend(["-p", f"DeviceAllow={node} r",
                        "-p", f"OpenFile={node}:{label}:read-only"])
    subprocess.run(command + ["/usr/bin/python3", "-IBu", str(Path(__file__).resolve()),
                              "--read"], check=True)


def inherited_inputs():
    uid = os.getuid()
    if not 61184 <= uid <= 65519 or os.getgid() != uid or set(os.getgroups()) - {uid}:
        raise RuntimeError("expected an isolated dynamic user")
    names = os.environ["LISTEN_FDNAMES"].split(":")
    if (int(os.environ["LISTEN_PID"]) != os.getpid() or os.environ["LISTEN_FDS"] != "2"
            or sorted(names) != sorted(DEVICES)):
        raise RuntimeError("expected two named descriptors from systemd")
    inputs = dict(enumerate(names, 3))
    for fd, label in inputs.items():
        if (fcntl.fcntl(fd, fcntl.F_GETFL) & os.O_ACCMODE) != os.O_RDONLY:
            raise RuntimeError(f"{label} must be read-only")
        if not os.path.samestat(os.fstat(fd), find_device(label).stat()):
            raise RuntimeError(f"wrong descriptor for {label}")
        os.set_blocking(fd, False)
    return inputs


def read_contacts(inputs):
    down = set()
    counts = dict.fromkeys(DEVICES, 0)
    deadline = time.monotonic() + 600
    quiet_until = None
    print(f"READY uid={os.getuid()} button and touch read-only")
    while True:
        now = time.monotonic()
        if quiet_until is not None and now >= quiet_until:
            print(f"PASS button={counts['button']} touch={counts['touch']} quiet=10s")
            return
        if now >= deadline:
            raise TimeoutError("missing input, release or quiet interval")
        limit = min(deadline, quiet_until or deadline)
        ready, _, _ = select.select(list(inputs), [], [], limit - now)
        for fd in ready:
            label = inputs[fd]
            data = os.read(fd, 64 * EVENT.size)
            if not data:
                raise RuntimeError(f"{label} disconnected")
            for _, _, kind, code, value in EVENT.iter_unpack(data):
                if kind == EV_SYN and code == SYN_DROPPED:
                    raise RuntimeError(f"lost {label} events")
                if kind != EV_KEY or code != DEVICES[label][2] or value == 2:
                    continue
                if value == 1 and label not in down:
                    down.add(label)
                elif value == 0 and label in down:
                    down.remove(label)
                    counts[label] += 1
                else:
                    raise RuntimeError(f"invalid {label} transition")
                print(f"{label} value={value} pairs={counts[label]}")
                quiet_until = time.monotonic() + 10 if all(counts.values()) and not down else None


if __name__ == "__main__":
    if sys.argv[1:] == ["--read"]:
        read_contacts(inherited_inputs())
    elif len(sys.argv) == 1 and os.geteuid() == 0:
        launch()
    else:
        raise SystemExit("start the installed check as an administrator without arguments")

#!/usr/bin/env python3
"""Guided ILI9341/XPT2046 evdev test for the NanoPi Zero2."""

from __future__ import annotations

import argparse
import fcntl
import importlib.util
import json
import math
import os
import select
import struct
import sys
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Event

from PIL import Image, ImageDraw


EV_SYN = 0x00
SYN_REPORT = 0
SYN_DROPPED = 3
EV_KEY = 0x01
EV_ABS = 0x03
BTN_TOUCH = 0x14A
ABS_X = 0x00
ABS_Y = 0x01
ABS_PRESSURE = 0x18
INPUT_EVENT = struct.Struct("llHHi")
ABS_INFO = struct.Struct("iiiiii")
TARGETS = ((25, 25), (214, 25), (120, 160), (25, 294), (214, 294))
GRID = tuple((x, y) for y in (18, 160, 301) for x in (18, 120, 221))
SIZE = (240, 320)
BACKGROUND = (8, 20, 48)
LABEL = (45, 72)
MISS_RADIUS = 45


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grid", action="store_true",
                        help="fit nine points, then validate them in reverse order")
    parser.add_argument("--event", help="event device; auto-detected by default")
    parser.add_argument("--bus", type=int, default=1)
    parser.add_argument("--device", type=int, default=0)
    parser.add_argument("--speed", type=int, default=1_000_000)
    parser.add_argument(
        "--timeout",
        type=float,
        default=60,
        help="seconds to wait for each highlighted target",
    )
    parser.add_argument("--gpiochip", default="/dev/gpiochip4")
    parser.add_argument("--dc", type=int, help="Override the display DC line offset")
    parser.add_argument("--reset", type=int, default=0)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("/tmp/xpt2046-guided-samples.json"),
    )
    args = parser.parse_args()
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("--timeout must be positive and finite")
    return args


def load_display_module():
    script = Path(__file__).with_name("test_ili9341.py")
    spec = importlib.util.spec_from_file_location("ili9341_test", script)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {script}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def find_event_device() -> str:
    matches = []
    for event in sorted(Path("/sys/class/input").glob("event*")):
        try:
            name = (event / "device/name").read_text().strip()
        except OSError:
            continue
        if name == "ADS7846 Touchscreen":
            matches.append(f"/dev/input/{event.name}")
    if len(matches) != 1:
        raise RuntimeError(f"expected one ADS7846 Touchscreen, found {matches}")
    return matches[0]


def read_abs_info(fd: int, axis: int) -> dict[str, int]:
    data = bytearray(ABS_INFO.size)
    fcntl.ioctl(fd, 0x80184540 + axis, data, True)
    value, minimum, maximum, fuzz, flat, resolution = ABS_INFO.unpack(data)
    return {
        "value": value,
        "minimum": minimum,
        "maximum": maximum,
        "fuzz": fuzz,
        "flat": flat,
        "resolution": resolution,
    }


def make_label(text, font):
    image = Image.new("RGB", (150, 31), BACKGROUND)
    ImageDraw.Draw(image).text((75, 15), text, font=font, fill="white", anchor="mm")
    return image


def marker(target: tuple[int, int], success: bool = False):
    # Render locally so letters from a full-screen label cannot enter the crosshair.
    x, y = target
    left, top = max(0, x - 25), max(0, y - 25)
    width = min(SIZE[0], x + 26) - left
    height = min(SIZE[1], y + 26) - top
    image = Image.new("RGB", (width, height), BACKGROUND)
    draw = ImageDraw.Draw(image)
    x, y = x - left, y - top
    color = (70, 255, 120) if success else (255, 220, 40)
    draw.ellipse((x - 16, y - 16, x + 16, y + 16), outline=color, width=5)
    draw.line((x - 24, y, x + 24, y), fill=color, width=3)
    draw.line((x, y - 24, x, y + 24), fill=color, width=3)
    draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(255, 70, 70))
    return image, (left, top)


def make_target(index: int, target: tuple[int, int], font, success: bool = False):
    """Full frame for the moving-bar example in the Armbian guide."""
    image = Image.new("RGB", SIZE, BACKGROUND)
    image.paste(make_label(f"TOUCH {index + 1}/{len(TARGETS)}", font), LABEL)
    image.paste(*marker(target, success))
    return image


def drain(fd: int) -> None:
    while True:
        try:
            if not os.read(fd, INPUT_EVENT.size * 64):
                return
        except BlockingIOError:
            return


def read_events(
    fd: int, timeout: float, cancelled: Event | None = None
) -> Iterator[tuple[int, int, int, bool]]:
    """Mark the end of each read so we never query live axes behind buffered events."""
    deadline = time.monotonic() + timeout
    while (remaining := deadline - time.monotonic()) > 0:
        # A failed SPI write or Ctrl+C must not leave the worker waiting for a tap.
        if cancelled is not None and cancelled.is_set():
            return
        wait = remaining if cancelled is None else min(0.1, remaining)
        ready, _, _ = select.select([fd], [], [], wait)
        if not ready:
            if wait == remaining:
                break
            continue
        try:
            data = os.read(fd, INPUT_EVENT.size * 64)
        except BlockingIOError:
            continue
        if not data or len(data) % INPUT_EVENT.size:
            raise OSError("Поток событий тачскрина оборвался.")
        count = len(data) // INPUT_EVENT.size
        for i, (_, _, event_type, code, value) in enumerate(INPUT_EVENT.iter_unpack(data), 1):
            yield event_type, code, value, i == count


def fill_unchanged_axes(fd: int, contact: dict[str, int]) -> None:
    # evdev can omit unchanged coordinates, especially on a stationary retry.
    missing = {
        key: read_abs_info(fd, axis)["value"]
        for key, axis in (("event_x", ABS_X), ("event_y", ABS_Y))
        if key not in contact
    }
    # A report queued during the ioctl could already describe another contact.
    if missing and not select.select([fd], [], [], 0)[0]:
        contact.update(missing)


def capture_touch(fd: int, timeout: float = 60, cancelled: Event | None = None) -> dict[str, int]:
    contact: dict[str, int] | None = None
    released = False
    dropped = False
    for event_type, code, value, last_in_read in read_events(fd, timeout, cancelled):
        if event_type == EV_SYN and code == SYN_DROPPED:
            # Discard the partial report. Never infer a new tap from a held pen.
            contact = None
            released = False
            dropped = True
        elif event_type == EV_SYN and code == SYN_REPORT:
            if dropped:
                dropped = False
                print("SYN_DROPPED. Отпустите стилус и повторите эту мишень.",
                      file=sys.stderr, flush=True)
            elif contact is not None:
                if last_in_read:
                    fill_unchanged_axes(fd, contact)
                if not released:
                    continue
                if "event_x" in contact and "event_y" in contact:
                    return contact
                contact = None
                released = False
                print("Неполные координаты. Повторите эту мишень.",
                      file=sys.stderr, flush=True)
        elif dropped:
            continue
        elif event_type == EV_KEY and code == BTN_TOUCH:
            if value == 1:
                contact = {}
                released = False
            elif value == 0 and contact is not None:
                released = True
        elif event_type == EV_ABS and contact is not None and not released:
            if code == ABS_X:
                contact["event_x"] = value
            elif code == ABS_Y:
                contact["event_y"] = value
            elif code == ABS_PRESSURE:
                contact["pressure"] = value
    raise TimeoutError("Время ожидания полного касания истекло.")


def fit_axis(samples: list[dict[str, int]], event_key: str, pixel_key: str):
    points = [(sample[event_key], sample[pixel_key]) for sample in samples]
    count = len(points)
    source_sum = sum(source for source, _ in points)
    target_sum = sum(target for _, target in points)
    source_squared = sum(source * source for source, _ in points)
    cross = sum(source * target for source, target in points)
    denominator = count * source_squared - source_sum * source_sum
    if not denominator:
        raise ValueError(f"Нет разброса координат по оси {event_key}.")
    slope = (count * cross - source_sum * target_sum) / denominator
    intercept = (target_sum - slope * source_sum) / count
    errors = [abs(slope * source + intercept - target) for source, target in points]
    return {"slope": slope, "intercept": intercept, "max_error_px": max(errors)}


def obvious_miss(sample, ranges):
    """Use only the driver's approximate portrait projection, never the fitted result."""
    offsets = []
    for axis, extent in zip(("x", "y"), SIZE):
        info = ranges[axis]
        span = info["maximum"] - info["minimum"]
        if span <= 0:
            raise ValueError(f"Некорректный диапазон evdev по оси {axis}.")
        pixel = (sample["event_" + axis] - info["minimum"]) * (extent - 1) / span
        offsets.append(pixel - sample["pixel_" + axis])
    return math.hypot(*offsets) > MISS_RADIUS


def score(samples, calibration):
    def residual(sample, axis):
        fit = calibration[axis]
        pixel = fit["slope"] * sample["event_" + axis] + fit["intercept"]
        return pixel - sample["pixel_" + axis]

    errors = [math.hypot(residual(s, "x"), residual(s, "y")) for s in samples]
    return {
        "rms_px": math.sqrt(sum(e * e for e in errors) / len(errors)),
        "max_px": max(errors),
        "errors_px": errors,
    }


def collect_pass(display, fd, font, targets, ranges, timeout, name):
    """Read during the yellow write. Only calibration targets may reject a miss."""
    samples = []
    region_bytes = 0

    def update(image, origin):
        nonlocal region_bytes
        display.show_region(image, *origin)
        region_bytes += 2 * image.width * image.height

    def read_contact(ready, cancelled, remaining):
        ready.set()
        return capture_touch(fd, remaining, cancelled)

    with ThreadPoolExecutor(max_workers=1) as reader:
        for index, target in enumerate(targets, 1):
            yellow, origin = marker(target)
            green, _ = marker(target, success=True)
            empty = Image.new("RGB", yellow.size, BACKGROUND)
            number = f"{index}/{len(targets)}"
            label = f"{name or 'TOUCH'} {number}"
            update(make_label(label, font), LABEL)
            deadline = time.monotonic() + timeout
            while True:
                drain(fd)
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("Время ожидания мишени истекло.")
                ready, cancelled = Event(), Event()
                try:
                    contact = reader.submit(read_contact, ready, cancelled, remaining)
                    ready.wait()
                    update(yellow, origin)
                    print("TARGET", label if name else number, f"pixel={target}", flush=True)
                    sample = contact.result()
                finally:
                    cancelled.set()
                sample["pixel_x"], sample["pixel_y"] = target
                if name == "B" or not obvious_miss(sample, ranges):
                    break
                print("RETRY", json.dumps(sample, sort_keys=True), flush=True)
                update(empty, origin)
                time.sleep(0.35)
                update(make_label(f"Повтор {number}", font), LABEL)

            samples.append(sample)
            print("CAPTURED", json.dumps(sample, sort_keys=True), flush=True)
            update(green, origin)
            time.sleep(0.35)
            update(empty, origin)

    return samples, region_bytes


def run_test(display, lcd, fd, args, event_device):
    ranges = {
        "x": read_abs_info(fd, ABS_X),
        "y": read_abs_info(fd, ABS_Y),
        "pressure": read_abs_info(fd, ABS_PRESSURE),
    }
    print("RANGES", json.dumps(ranges, sort_keys=True), flush=True)
    display.initialize()
    display.show(Image.new("RGB", SIZE, BACKGROUND))
    font = lcd.load_font(18)
    samples, total = collect_pass(display, fd, font, GRID if args.grid else TARGETS,
                                  ranges, args.timeout, "A" if args.grid else "")
    calibration = {axis: fit_axis(samples, "event_" + axis, "pixel_" + axis)
                   for axis in ("x", "y")}
    result = {"event_device": event_device, "ranges": ranges,
              "samples": samples, "calibration": calibration}
    error = score(samples, calibration)
    if args.grid:
        # A9 and B1 share a position. Require a second deliberate tap.
        time.sleep(1)
        validation, extra = collect_pass(display, fd, font, GRID[::-1], ranges, args.timeout, "B")
        total += extra
        result["validation_samples"] = validation
        result["error_A"] = error
        error = result["error_B"] = score(validation, calibration)
        print("ERROR A", json.dumps(result["error_A"], sort_keys=True), flush=True)
    print("ERROR B" if args.grid else "ERROR", json.dumps(error, sort_keys=True), flush=True)
    print(f"TARGET_BYTES {total}", flush=True)

    image = Image.new("RGB", SIZE, (10, 80, 35))
    draw = ImageDraw.Draw(image)
    draw.text((120, 90), "EVDEV TOUCH", font=lcd.load_font(24), fill="white", anchor="mm")
    draw.text((120, 132), "OK  9 + 9" if args.grid else "OK  5 / 5",
              font=lcd.load_font(25), fill="white", anchor="mm")
    for y, title, key in ((190, "RMS", "rms_px"), (220, "MAX", "max_px")):
        draw.text((120, y), f"{title}  {error[key]:.2f} px", font=font, fill="white", anchor="mm")

    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    display.show(image)
    print(f"SAVED {args.output}", flush=True)
    print("CALIBRATION", json.dumps(calibration, sort_keys=True), flush=True)


def main() -> None:
    args = parse_args()
    event_device = args.event or find_event_device()
    lcd = load_display_module()
    dc = lcd.DEFAULT_DC if args.dc is None else args.dc
    with closing(lcd.ILI9341(args.gpiochip, dc, args.reset, args.bus,
                             args.device, args.speed, 0)) as display:
        fd = os.open(event_device, os.O_RDONLY | os.O_NONBLOCK)
        try:
            run_test(display, lcd, fd, args, event_device)
        finally:
            os.close(fd)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from error

#!/usr/bin/env python3
"""Count presses of the NanoPi Zero2 header button through Linux evdev."""

import argparse
import struct
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import BinaryIO

DEVICE_NAME = "NanoPi Zero2 header button"
# Native Linux struct input_event on the target (Ubuntu arm64).
INPUT_EVENT = struct.Struct("@llHHi")
EV_SYN = 0
SYN_DROPPED = 3
EV_KEY = 1
KEY_PROG1 = 148


def find_button() -> Path:
    matches = []
    for entry in Path("/sys/class/input").glob("event*"):
        try:
            name = (entry / "device/name").read_text().strip()
        except FileNotFoundError:
            continue
        if name == DEVICE_NAME:
            matches.append(Path("/dev/input") / entry.name)
    if not matches:
        raise RuntimeError(f"Устройство «{DEVICE_NAME}» не найдено. Проверь Device Tree.")
    if len(matches) > 1:
        raise RuntimeError(f"Найдено несколько устройств «{DEVICE_NAME}». Укажи --event.")
    return matches[0]


def button_events(data: bytes) -> Iterator[tuple[int, int]]:
    """Yield the evdev timestamp in microseconds and raw KEY_PROG1 value."""
    if len(data) % INPUT_EVENT.size:
        raise RuntimeError("Поток оборвался посреди события ввода.")
    for seconds, micros, event_type, code, value in INPUT_EVENT.iter_unpack(data):
        if event_type == EV_SYN and code == SYN_DROPPED:
            raise RuntimeError("Ядро сообщило о потере событий. Счётчик прерван.")
        if event_type == EV_KEY and code == KEY_PROG1:
            yield seconds * 1_000_000 + micros, value


def count_presses(stream: BinaryIO) -> None:
    presses = 0
    while record := stream.read(INPUT_EVENT.size):
        for _, value in button_events(record):
            if value == 1:
                presses += 1
                print(f"Нажатий: {presses}", flush=True)
            elif value == 0:
                print("Кнопка отпущена", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Считать нажатия кнопки NanoPi Zero2.")
    parser.add_argument("--event", type=Path, help="путь к /dev/input/eventX (по умолчанию автопоиск)")
    args = parser.parse_args()
    try:
        path = args.event or find_button()
        with path.open("rb") as stream:
            print(f"Устройство: {path}. Для выхода нажми Ctrl+C.", file=sys.stderr)
            count_presses(stream)
    except KeyboardInterrupt:
        return 0
    except (OSError, RuntimeError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

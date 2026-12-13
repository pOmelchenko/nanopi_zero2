#!/usr/bin/env python3
"""Change the ILI9341 counter and color on each NanoPi Zero2 button press."""

import argparse
from contextlib import closing

from PIL import Image, ImageDraw

from button_counter import INPUT_EVENT, button_events, find_button
from test_ili9341 import DEFAULT_DC, DEFAULT_GPIOCHIP, DEFAULT_RESET, ILI9341, load_font

INK = "#0B1423"
COLORS = ("#5EF1BD", "#FF8D67", "#69C4FF", "#FFDA57", "#C39AFF")
CARD = (16, 64)
SWATCHES = (40, 230)


def press_label(count: int) -> str:
    if 11 <= count % 100 <= 14:
        return "НАЖАТИЙ"
    if count % 10 == 1:
        return "НАЖАТИЕ"
    if 2 <= count % 10 <= 4:
        return "НАЖАТИЯ"
    return "НАЖАТИЙ"


def counter_image(count: int) -> Image.Image:
    image = Image.new("RGB", (208, 150), INK)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((0, 0, 207, 149), radius=24, fill=COLORS[count % len(COLORS)])
    digits = str(count)
    font = load_font(min(112, 248 // len(digits)))
    draw.text((104, 60), digits, font=font, anchor="mm", fill=INK)
    draw.text((104, 122), press_label(count), font=load_font(17), anchor="mm", fill=INK)
    return image


def swatches(count: int) -> Image.Image:
    image = Image.new("RGB", (160, 24), INK)
    draw = ImageDraw.Draw(image)
    for index, color in enumerate(COLORS):
        x = 16 + 32 * index
        draw.ellipse((x - 6, 6, x + 6, 18), fill=color)
        if index == count % len(COLORS):
            draw.ellipse((x - 11, 1, x + 11, 23), outline=color, width=2)
    return image


def initial_screen() -> Image.Image:
    image = Image.new("RGB", (240, 320), INK)
    draw = ImageDraw.Draw(image)
    draw.text((120, 32), "NanoPi Zero2", font=load_font(21), anchor="mm", fill="white")
    image.paste(counter_image(0), CARD)
    image.paste(swatches(0), SWATCHES)
    # Side view of the physical pushbutton next to the prompt.
    draw.rounded_rectangle((29, 282, 50, 292), radius=2, outline="white", width=2)
    draw.rectangle((34, 276, 45, 279), fill="white")
    draw.text((61, 284), "Нажми кнопку", font=load_font(18), anchor="lm", fill="white")
    return image


def run(display: ILI9341) -> None:
    path = find_button()
    display.initialize()
    display.show(initial_screen())
    # Unbuffered evdev reads return the available events without waiting for 64.
    with path.open("rb", buffering=0) as stream:
        print(f"Ready on {path}, count=0", flush=True)
        count = 0
        while data := stream.read(64 * INPUT_EVENT.size):
            previous = count
            for timestamp, value in button_events(data):
                if value == 1:
                    count += 1
                print(f"{timestamp} KEY_PROG1 value={value} count={count}", flush=True)
            # A burst can arrive during an SPI transfer. Show its final count.
            if count != previous:
                display.show_region(swatches(count), *SWATCHES)
                display.show_region(counter_image(count), *CARD)
                print(f"Displayed count={count}", flush=True)
    raise RuntimeError("Button input stream closed")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bus", type=int, default=1, help="Linux SPI bus (default: 1)")
    parser.add_argument("--speed", type=int, default=1_000_000, help="SPI clock in Hz (default: 1000000)")
    args = parser.parse_args()
    if args.bus < 0 or args.speed <= 0:
        parser.error("Use a nonnegative bus number and a positive SPI clock.")
    display = ILI9341(
        DEFAULT_GPIOCHIP, DEFAULT_DC, DEFAULT_RESET,
        bus=args.bus, device=0, speed_hz=args.speed, rotation=0,
    )
    with closing(display):
        run(display)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (OSError, RuntimeError) as error:
        raise SystemExit(str(error)) from error

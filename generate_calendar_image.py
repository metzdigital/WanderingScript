#!/usr/bin/env python3
"""Generate a calendar-style event image from a source photo and event metadata."""

from __future__ import annotations

import argparse
import re
from datetime import datetime
from pathlib import Path
from typing import Iterable, List

from PIL import Image, ImageDraw, ImageFont

# Canvas/layout values derived from the provided examples.
CANVAS_WIDTH = 384
CANVAS_HEIGHT = 787
IMAGE_BOX_HEIGHT = 569
BACKGROUND_COLOR = (245, 245, 245)

DATE_Y = 570
DESC_TOP_Y = 610
DESC_BOTTOM_Y = 744
LOCATION_Y = 750
TEXT_BOX_WIDTH = 360

DATE_COLOR = (0, 0, 0)
DESC_COLOR = (0, 0, 0)
LOCATION_COLOR = (200, 0, 0)

DEFAULT_FONT = "/System/Library/Fonts/Supplemental/Times New Roman.ttf"
DEFAULT_BOLD_FONT = "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf"
DEFAULT_BOLD_ITALIC_FONT = "/System/Library/Fonts/Supplemental/Times New Roman Bold Italic.ttf"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Create a calendar image using: source image, date text, event text, and location text."
        )
    )
    parser.add_argument("image_path", type=Path, help="Path to source image (jpg/png/webp/etc.)")
    parser.add_argument("date_text", type=str, help='Date text (e.g. "March 25, 2026")')
    parser.add_argument("event_text", type=str, help='Event description text (e.g. "Mentor Night and UFO Swap")')
    parser.add_argument("location_text", type=str, help='Location text (e.g. "In Person" or "Zoom")')
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Output directory (default: input image directory)",
    )
    parser.add_argument(
        "--output-name",
        type=str,
        default=None,
        help="Optional exact output filename (overrides date-based MM_YY_Calendar.jpg naming)",
    )
    return parser.parse_args()


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype(path, size=size)
    except OSError:
        return ImageFont.load_default()


def parse_date_for_filename(date_text: str) -> str | None:
    formats: Iterable[str] = (
        "%B %d, %Y",
        "%b %d, %Y",
        "%B %d %Y",
        "%b %d %Y",
        "%m/%d/%Y",
        "%m-%d-%Y",
        "%Y-%m-%d",
        "%m_%d_%Y",
    )
    cleaned = date_text.strip()

    for fmt in formats:
        try:
            dt = datetime.strptime(cleaned, fmt)
            return dt.strftime("%m_%y_Calendar.jpg")
        except ValueError:
            continue

    m = re.search(r"(\d{1,2})\D+(\d{4})", cleaned)
    if m:
        month = int(m.group(1))
        year = int(m.group(2))
        if 1 <= month <= 12:
            dt = datetime(year=year, month=month, day=1)
            return dt.strftime("%m_%y_Calendar.jpg")

    return None


def center_text_x(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont) -> int:
    left, _, right, _ = draw.textbbox((0, 0), text=text, font=font)
    text_w = right - left
    return (CANVAS_WIDTH - text_w) // 2


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> List[str]:
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    if not paragraphs:
        return [""]

    lines: List[str] = []
    for paragraph in paragraphs:
        words = paragraph.split()
        if not words:
            continue

        current = words[0]
        for word in words[1:]:
            candidate = f"{current} {word}"
            left, _, right, _ = draw.textbbox((0, 0), text=candidate, font=font)
            if right - left <= max_width:
                current = candidate
            else:
                lines.append(current)
                current = word
        lines.append(current)
    return lines


def fit_event_font(
    draw: ImageDraw.ImageDraw,
    text: str,
    font_path: str,
    max_width: int,
    max_height: int,
    min_size: int = 20,
    max_size: int = 72,
) -> tuple[ImageFont.ImageFont, List[str], int]:
    best_font: ImageFont.ImageFont | None = None
    best_lines: List[str] = []
    best_spacing = 0

    for size in range(max_size, min_size - 1, -1):
        font = load_font(font_path, size)
        lines = wrap_text(draw, text, font, max_width)
        if not lines:
            continue

        boxes = [draw.textbbox((0, 0), line, font=font) for line in lines]
        line_heights = [(b[3] - b[1]) for b in boxes]
        max_line_width = max((b[2] - b[0]) for b in boxes)

        if max_line_width > max_width:
            continue

        if len(lines) == 1:
            spacing = 0
        else:
            spacing = max(8, int(size * 0.06))

        total_height = sum(line_heights) + spacing * (len(lines) - 1)
        if total_height <= max_height:
            best_font = font
            best_lines = lines
            best_spacing = spacing
            break

    if best_font is None:
        fallback_font = load_font(font_path, min_size)
        return fallback_font, wrap_text(draw, text, fallback_font, max_width), 8

    return best_font, best_lines, best_spacing


def compose_top_image(source: Image.Image) -> Image.Image:
    src = source.convert("RGB")
    src_w, src_h = src.size
    target_w = CANVAS_WIDTH
    target_h = IMAGE_BOX_HEIGHT

    # Scale to fully cover the target box, then center-crop.
    scale = max(target_w / src_w, target_h / src_h)
    new_w = int(round(src_w * scale))
    new_h = int(round(src_h * scale))
    resized = src.resize((new_w, new_h), Image.Resampling.LANCZOS)

    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    right = left + target_w
    bottom = top + target_h

    return resized.crop((left, top, right, bottom))


def generate_image(image_path: Path, date_text: str, event_text: str, location_text: str, output_path: Path) -> None:
    source = Image.open(image_path)

    canvas = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), color=BACKGROUND_COLOR)
    top_image = compose_top_image(source)
    canvas.paste(top_image, (0, 0))

    draw = ImageDraw.Draw(canvas)

    date_font = load_font(DEFAULT_FONT, 30)
    location_font = load_font(DEFAULT_BOLD_ITALIC_FONT, 36)

    desc_font, desc_lines, desc_spacing = fit_event_font(
        draw=draw,
        text=event_text,
        font_path=DEFAULT_BOLD_FONT,
        max_width=TEXT_BOX_WIDTH,
        max_height=(DESC_BOTTOM_Y - DESC_TOP_Y),
        min_size=20,
        max_size=72,
    )

    date_x = center_text_x(draw, date_text, date_font)
    draw.text((date_x, DATE_Y), date_text, fill=DATE_COLOR, font=date_font)

    line_boxes = [draw.textbbox((0, 0), line, font=desc_font) for line in desc_lines]
    line_heights = [(b[3] - b[1]) for b in line_boxes]
    y = DESC_TOP_Y

    for line, h in zip(desc_lines, line_heights):
        x = center_text_x(draw, line, desc_font)
        draw.text((x, y), line, fill=DESC_COLOR, font=desc_font)
        y += h + desc_spacing

    location_x = center_text_x(draw, location_text, location_font)
    draw.text((location_x, LOCATION_Y), location_text, fill=LOCATION_COLOR, font=location_font)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path, format="JPEG", quality=95)


def main() -> None:
    args = parse_args()

    if not args.image_path.exists():
        raise FileNotFoundError(f"Input image not found: {args.image_path}")

    output_dir = args.output_dir or args.image_path.parent

    if args.output_name:
        output_name = args.output_name
    else:
        output_name = parse_date_for_filename(args.date_text)
        if output_name is None:
            output_name = "output_Calendar.jpg"

    output_path = output_dir / output_name
    generate_image(
        image_path=args.image_path,
        date_text=args.date_text,
        event_text=args.event_text,
        location_text=args.location_text,
        output_path=output_path,
    )

    print(output_path)


if __name__ == "__main__":
    main()

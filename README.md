# Calendar Image Generator

This project creates event poster images in a fixed calendar style.

The script:
- Takes an input image plus event metadata
- Produces a fixed-size output image (`384x787`)
- Places a fixed-size top image area (`384x569`) by scaling and center-cropping the source image
- Draws centered text on a light background:
  - Date (fixed font size and position)
  - Event description (largest bold size that fits the allowed area)
  - Location text (fixed font size and position, red italic bold)
- Saves the output as `MM_YY_Calendar.jpg` when the date can be parsed

## File

- `generate_calendar_image.py`

## Requirements

- Python 3.9+
- Pillow

Install dependency:

```bash
python3 -m pip install pillow
```

If you are using this repo's virtual environment:

```bash
.venv/bin/pip install pillow
```

## Usage

```bash
python generate_calendar_image.py <image_path> <date_text> <event_text> <location_text> [--output-dir DIR] [--output-name NAME]
```

### Positional arguments

- `image_path`: Path to the source image (`jpg`, `png`, `webp`, etc.)
- `date_text`: Date to display (example: `"March 25, 2026"`)
- `event_text`: Main event description text
- `location_text`: Location/mode text (example: `"In Person"`, `"Zoom"`)

### Optional arguments

- `--output-dir DIR`: Where to save the result (default: input image directory)
- `--output-name NAME`: Exact output filename. If omitted, the script tries to generate `MM_YY_Calendar.jpg` from `date_text`.

## Examples

Create one image:

```bash
.venv/bin/python generate_calendar_image.py \
  ImageTests/test_image1.jpg \
  "March 25, 2026" \
  "Mentor Night and UFO Swap" \
  "In Person" \
  --output-dir Generated
```

Batch-style manual runs:

```bash
.venv/bin/python generate_calendar_image.py ImageTests/test_image1.jpg "March 25, 2026" "Mentor Night and UFO Swap" "In Person" --output-dir Generated
.venv/bin/python generate_calendar_image.py ImageTests/test_image2.jpg "June 24, 2026" "The Summer Picnic" "In Person" --output-dir Generated
.venv/bin/python generate_calendar_image.py ImageTests/test_image3.webp "September 23, 2026" "Guild Challenge Reveal" "In Person" --output-dir Generated
```

## Output behavior details

- Canvas is always `384x787`.
- Top image region is always `384x569`.
- Source image is resized to fully cover that region, then center-cropped.
- Date and location use fixed sizes/positions for consistent layout.
- Event description wraps and auto-sizes to the largest font that fits.
- All text is center-aligned horizontally.

## Notes

- The script uses Times New Roman fonts from macOS system paths.
- If those fonts are unavailable, Pillow falls back to its default font.

"""Generate a synthetic test fixture with known geometry."""
import argparse
import sys
from io import BytesIO
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from mapping_io import publish


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).with_name("scene.png"),
                        help="output PNG path (default scene.png beside this script)")
    parser.add_argument("--force", action="store_true", help="replace existing fixture")
    args = parser.parse_args()
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        parser.error("Install Pillow with python -m pip install Pillow or use the included scene.png")
    try:
        image = Image.new("RGB", (800, 400), "#eff6ff")
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 320, 799, 399), fill="#c3d8dc")
        draw.ellipse((80, 120, 280, 320), fill="#1762bd")
        draw.ellipse((118, 154, 154, 190), fill="#93c5fd")
        draw.rectangle((480, 120, 680, 320), fill="#653a98")
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        publish(args.out, buffer.getvalue(), args.force)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

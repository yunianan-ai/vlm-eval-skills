"""Draw validated, normalized boxes with 1-based claim numbers."""
import argparse
import hashlib
import sys
from io import BytesIO
from pathlib import Path
# Embedded Python may omit the script directory from its import path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mapping_io import publish
from validate_mapping import load_map, validate

COLORS = {"direct_visible": "#00843d", "inferred": "#ffcc00", "unsupported": "#dc2020"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="source image in annotation orientation")
    parser.add_argument("mapping", type=Path, help="claim map JSON")
    parser.add_argument("output", type=Path, help="new image path, e.g. overlay.png")
    parser.add_argument("--force", action="store_true", help="replace existing overlay")
    args = parser.parse_args()
    try:
        from PIL import Image, ImageDraw, ImageOps
    except ImportError:
        print("Overlay skipped. Install Pillow with python -m pip install Pillow", file=sys.stderr)
        return
    try:
        if args.output.resolve() in (args.image.resolve(), args.mapping.resolve()):
            raise ValueError("use a separate output file")
        data = load_map(args.mapping)
        validate(data)
        expected = data.get("image_sha256")
        if "image_sha256" in data:
            with args.image.open("rb") as stream:
                digest = hashlib.sha256()
                for chunk in iter(lambda: stream.read(1048576), b""):
                    digest.update(chunk)
            if not isinstance(expected, str) or expected.lower() != digest.hexdigest():
                raise ValueError("image_sha256 mismatch: check the original image")
        elif data.get("image") and Path(str(data["image"]).replace(chr(92), "/")).name != args.image.name:
            print("Warning: image filename differs from mapping. Verify the source image.", file=sys.stderr)
        with Image.open(args.image) as src:
            image = ImageOps.exif_transpose(src).convert("RGB")
        draw = ImageDraw.Draw(image)
        w, h = image.size
        for i, claim in enumerate(data["claims"], 1):
            box = claim["evidence_region"].get("bbox")
            if box is None:
                continue
            x, y, right, bottom = [round(v * span) for v, span in zip(box, (w-1, h-1)*2)]
            color = COLORS[claim["evidence_level"]]
            draw.rectangle((x, y, right, bottom), outline=color, width=4)
            width = 8 * len(str(i)) + 10
            x, y = max(0, min(x, w-width)), max(0, min(y-20, h-20))
            draw.rectangle((x, y, x+width, y+19), fill=color)
            draw.text((x+5, y+3), str(i), fill="black" if color == "#ffcc00" else "white")
        buffer = BytesIO()
        fmt = Image.registered_extensions().get(args.output.suffix.lower())
        if not fmt:
            raise ValueError("unknown output format")
        image.save(buffer, format=fmt)
        publish(args.output, buffer.getvalue(), args.force, (args.image, args.mapping))
    except (OSError, ValueError, Image.DecompressionBombError, RecursionError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

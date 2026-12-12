"""Render catalogue pages to PNG so nutrition values can be checked by eye.

The catalogue tables are outlined artwork, so text extraction returns nothing.
Usage: python scripts/render_catalogue.py <catalogue.pdf> <output_dir>
"""
import sys
from pathlib import Path

import pypdfium2 as pdfium


def main(pdf_path: str, output_dir: str) -> None:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    document = pdfium.PdfDocument(pdf_path)
    for number in range(len(document)):
        target = out / f"page-{number + 1:02}.png"
        document[number].render(scale=1.1).to_pil().save(target)
        print(target)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

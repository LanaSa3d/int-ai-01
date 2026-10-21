"""Render PDF pages into compact contact sheets for visual QA."""

import sys
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image, ImageDraw


def render(pdf_path: Path, out_path: Path) -> None:
    pdf = pdfium.PdfDocument(pdf_path)
    thumbs = []
    for number, page in enumerate(pdf, 1):
        image = page.render(scale=0.55).to_pil().convert("RGB")
        image.thumbnail((430, 560))
        canvas = Image.new("RGB", (450, 600), "white")
        canvas.paste(image, ((450 - image.width) // 2, 24))
        ImageDraw.Draw(canvas).text((12, 575), f"Page {number}", fill="black")
        thumbs.append(canvas)
    cols = 3
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 450, rows * 600), "#d9dde2")
    for index, thumb in enumerate(thumbs):
        sheet.paste(thumb, ((index % cols) * 450, (index // cols) * 600))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)


if __name__ == "__main__":
    render(Path(sys.argv[1]), Path(sys.argv[2]))

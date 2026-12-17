"""Combine the individual SVG sheets and package the prototype deliverables."""
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import cairosvg
from pypdf import PdfReader, PdfWriter

from build import PARTS

HERE = Path(__file__).resolve().parent
MODEL = HERE / "model"


def main():
    writer = PdfWriter()
    for part, (title, _, _) in PARTS.items():
        sheet = MODEL / "drawings" / f"{part}.svg"
        page = PdfReader(BytesIO(cairosvg.svg2pdf(url=str(sheet), output_width=794, output_height=782))).pages[0]
        writer.add_page(page)
        writer.add_outline_item(title=title, page_number=len(writer.pages)-1)
    writer.add_metadata({"/Title": "HachimoDock R06 · 分件尺寸图纸"})
    with (MODEL / "HachimoDock-R06-part-drawings.pdf").open("wb") as handle:
        writer.write(handle)
    with ZipFile(HERE / "HachimoDock-R06-prototype.zip", "w", ZIP_DEFLATED) as archive:
        files = [*MODEL.rglob("*"), *HERE.glob("*.sculta"), *HERE.glob("*.py"), HERE / "README.md"]
        for file in sorted(files):
            if file.is_file():
                archive.write(file, file.relative_to(HERE))


if __name__ == "__main__":
    main()

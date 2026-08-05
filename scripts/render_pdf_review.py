from __future__ import annotations

import argparse
from pathlib import Path

try:
    import pypdfium2 as pdfium
    from PIL import Image, ImageDraw
except ImportError as exc:
    raise SystemExit(
        "Missing PDF review dependency. Use the Codex bundled Python runtime "
        "or install pypdfium2 and Pillow."
    ) from exc


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Render every PDF page and build contact sheets for visual review."
    )
    parser.add_argument("pdf", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--scale", type=float, default=1.35)
    parser.add_argument("--per-sheet", type=int, default=6)
    args = parser.parse_args()

    if not args.pdf.is_file():
        raise SystemExit(f"PDF not found: {args.pdf}")
    if args.output_dir.exists() and any(args.output_dir.iterdir()):
        raise SystemExit(f"refusing to overwrite non-empty output: {args.output_dir}")
    if args.per_sheet < 1 or args.per_sheet > 12:
        raise SystemExit("--per-sheet must be between 1 and 12")

    pages_dir = args.output_dir / "pdf_pages"
    sheets_dir = args.output_dir / "contact_sheets"
    pages_dir.mkdir(parents=True, exist_ok=True)
    sheets_dir.mkdir(parents=True, exist_ok=True)

    pdf = pdfium.PdfDocument(args.pdf)
    if len(pdf) == 0:
        raise SystemExit("PDF has no pages")

    page_paths: list[Path] = []
    for index in range(len(pdf)):
        bitmap = pdf[index].render(scale=args.scale)
        image = bitmap.to_pil().convert("RGB")
        target = pages_dir / f"page-{index + 1:03d}.png"
        image.save(target, optimize=True)
        page_paths.append(target)

    columns = 3 if args.per_sheet > 4 else 2
    rows = (args.per_sheet + columns - 1) // columns
    cell_w, cell_h = 420, 594
    for start in range(0, len(page_paths), args.per_sheet):
        group = page_paths[start : start + args.per_sheet]
        sheet = Image.new(
            "RGB",
            (cell_w * columns + 80, cell_h * rows + 90),
            "#dfe4ea",
        )
        draw = ImageDraw.Draw(sheet)
        for offset, page_path in enumerate(group):
            with Image.open(page_path) as page:
                page.thumbnail(
                    (cell_w - 24, cell_h - 40), Image.Resampling.LANCZOS
                )
                x = 20 + (offset % columns) * cell_w
                y = 36 + (offset // columns) * cell_h
                sheet.paste(
                    page,
                    (x + (cell_w - page.width) // 2, y + 18),
                )
                draw.text((x + 6, y), f"PAGE {start + offset + 1}", fill="#17202b")
        target = sheets_dir / f"sheet-{start // args.per_sheet + 1:02d}.jpg"
        sheet.save(target, quality=88, optimize=True)

    with Image.open(page_paths[0]) as first:
        sheet_count = (len(page_paths) + args.per_sheet - 1) // args.per_sheet
        print(
            f"pages={len(page_paths)} page_pixels={first.width}x{first.height} "
            f"contact_sheets={sheet_count} output={args.output_dir}"
        )


if __name__ == "__main__":
    main()

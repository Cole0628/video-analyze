from __future__ import annotations

import argparse
import html
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

try:
    from pypdf import PdfReader
except ImportError as exc:
    raise SystemExit(
        "Missing PDF validation dependency. Use the Codex bundled Python runtime "
        "or install pypdf."
    ) from exc


BANNED_TITLE_PHRASES = (
    "不看视频",
    "看完视频",
    "视频纪要",
    "视频总结",
    "独立学习版",
    "ai 总结",
)
ANCHOR_RE = re.compile(
    r"<!--\s*video-analyze:\s*(\{[^\r\n]*\})\s*-->", re.IGNORECASE
)
MD_IMAGE_RE = re.compile(r"!\[[^\]]*]\(([^)]+)\)")
MD_HTML_IMAGE_RE = re.compile(r"<img\b[^>]*\bsrc=[\"']([^\"']+)[\"']", re.I)


class CourseHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.in_title = False
        self.in_h1 = False
        self.title_parts: list[str] = []
        self.h1_parts: list[str] = []
        self.images: list[str] = []

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        lowered = tag.casefold()
        if lowered == "title":
            self.in_title = True
        elif lowered == "h1" and not self.h1_parts:
            self.in_h1 = True
        elif lowered == "img":
            values = dict(attrs)
            if values.get("src"):
                self.images.append(str(values["src"]))

    def handle_endtag(self, tag: str) -> None:
        lowered = tag.casefold()
        if lowered == "title":
            self.in_title = False
        elif lowered == "h1":
            self.in_h1 = False

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self.in_h1:
            self.h1_parts.append(data)


def normalize(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(value)).strip()


def squash(value: str) -> str:
    return re.sub(r"\s+", "", html.unescape(value)).casefold()


def local_asset(base: Path, raw: str) -> Path | None:
    value = raw.strip().strip("<>").split("#", 1)[0].split("?", 1)[0]
    if not value or re.match(r"^(?:https?:|data:|mailto:)", value, re.I):
        return None
    return (base / value).resolve()


def frontmatter_title(markdown: str) -> str:
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n", markdown, re.S)
    if not match:
        return ""
    title_match = re.search(r"^title:\s*[\"']?(.+?)[\"']?\s*$", match.group(1), re.M)
    return normalize(title_match.group(1)) if title_match else ""


def markdown_h1(markdown: str) -> str:
    body = re.sub(r"^---\s*\n.*?\n---\s*\n", "", markdown, count=1, flags=re.S)
    match = re.search(r"^#\s+(.+?)\s*$", body, re.M)
    return normalize(match.group(1)) if match else ""


def check_anchor(payload: str, index: int, errors: list[str]) -> dict[str, Any] | None:
    try:
        data = json.loads(payload)
    except json.JSONDecodeError as exc:
        errors.append(f"anchor {index} is invalid JSON: {exc}")
        return None
    required = {"source", "start", "end", "evidence", "frames"}
    missing = sorted(required - set(data))
    if missing:
        errors.append(f"anchor {index} missing fields: {', '.join(missing)}")
    if not isinstance(data.get("frames"), list):
        errors.append(f"anchor {index} frames must be a list")
    return data


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate a Video_Analyze learning package."
    )
    parser.add_argument("--markdown", required=True, type=Path)
    parser.add_argument("--html", required=True, type=Path)
    parser.add_argument("--pdf", required=True, type=Path)
    parser.add_argument("--require-anchors", action="store_true")
    parser.add_argument("--min-images", type=int, default=1)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    errors: list[str] = []
    warnings: list[str] = []
    for path in (args.markdown, args.html, args.pdf):
        if not path.is_file():
            errors.append(f"missing file: {path}")
    if errors:
        result = {"ok": False, "errors": errors, "warnings": warnings}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        raise SystemExit(1)

    markdown = args.markdown.read_text(encoding="utf-8")
    html_text = args.html.read_text(encoding="utf-8")
    md_title = frontmatter_title(markdown)
    md_h1 = markdown_h1(markdown)

    html_parser = CourseHTMLParser()
    html_parser.feed(html_text)
    html_title = normalize("".join(html_parser.title_parts))
    html_h1 = normalize("".join(html_parser.h1_parts))

    for label, value in (
        ("Markdown frontmatter title", md_title),
        ("Markdown H1", md_h1),
        ("HTML title", html_title),
        ("HTML H1", html_h1),
    ):
        if not value:
            errors.append(f"{label} is missing")
        lowered = value.casefold()
        for phrase in BANNED_TITLE_PHRASES:
            if phrase.casefold() in lowered:
                errors.append(f"{label} contains banned production framing: {phrase}")

    nonempty_titles = [value for value in (md_title, md_h1, html_title, html_h1) if value]
    if nonempty_titles and any(
        squash(value) != squash(nonempty_titles[0]) for value in nonempty_titles[1:]
    ):
        errors.append("course titles are inconsistent across Markdown and HTML")

    anchors = ANCHOR_RE.findall(markdown)
    parsed_anchors = [
        check_anchor(payload, index, errors)
        for index, payload in enumerate(anchors, start=1)
    ]
    if args.require_anchors and not anchors:
        errors.append("no video-analyze source anchors found")
    if "video-analyze:" in html_text.casefold():
        errors.append("source anchors leaked into HTML")

    md_asset_values = MD_IMAGE_RE.findall(markdown) + MD_HTML_IMAGE_RE.findall(
        markdown
    )
    md_assets = [
        local_asset(args.markdown.parent, match)
        for match in md_asset_values
    ]
    html_assets = [
        local_asset(args.html.parent, value) for value in html_parser.images
    ]
    local_md_assets = [path for path in md_assets if path is not None]
    local_html_assets = [path for path in html_assets if path is not None]
    if len(local_md_assets) < args.min_images:
        errors.append(
            f"Markdown has {len(local_md_assets)} local images; "
            f"minimum is {args.min_images}"
        )
    for path in local_md_assets + local_html_assets:
        if not path.is_file():
            errors.append(f"missing local asset: {path}")

    reader = PdfReader(str(args.pdf))
    page_count = len(reader.pages)
    if page_count < 1:
        errors.append("PDF has no pages")
        pdf_text = ""
    else:
        pdf_text = "\n".join(page.extract_text() or "" for page in reader.pages)
    if md_h1 and squash(md_h1) not in squash(pdf_text[:3000]):
        errors.append("course title was not found in extracted first-page PDF text")
    if len(squash(pdf_text)) < 200:
        warnings.append("PDF contains little extractable text; verify whether it is image-only")

    result = {
        "ok": not errors,
        "titles": {
            "markdown_frontmatter": md_title,
            "markdown_h1": md_h1,
            "html_title": html_title,
            "html_h1": html_h1,
        },
        "anchors": len([item for item in parsed_anchors if item is not None]),
        "markdown_images": len(local_md_assets),
        "html_images": len(local_html_assets),
        "pdf_pages": page_count,
        "errors": errors,
        "warnings": warnings,
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(
            f"ok={result['ok']} anchors={result['anchors']} "
            f"markdown_images={result['markdown_images']} "
            f"html_images={result['html_images']} pdf_pages={page_count}"
        )
        for warning in warnings:
            print(f"WARNING: {warning}")
        for error in errors:
            print(f"ERROR: {error}")
    raise SystemExit(0 if result["ok"] else 1)


if __name__ == "__main__":
    main()

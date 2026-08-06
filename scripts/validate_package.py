from __future__ import annotations

import argparse
import html
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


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
COVERAGE_STATUSES = {"included", "deduplicated", "excluded"}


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
    if not isinstance(data.get("source"), str) or not data.get("source", "").strip():
        errors.append(f"anchor {index} source must be a non-empty string")
    return data


def timestamp_seconds(value: Any) -> float | None:
    if not isinstance(value, str) or not value.strip():
        return None
    parts = value.strip().split(":")
    if len(parts) not in (2, 3):
        return None
    try:
        numbers = [float(part) for part in parts]
    except ValueError:
        return None
    if len(numbers) == 2:
        return numbers[0] * 60 + numbers[1]
    return numbers[0] * 3600 + numbers[1] * 60 + numbers[2]


def markdown_headings(markdown: str) -> set[str]:
    body = re.sub(r"^---\s*\n.*?\n---\s*\n", "", markdown, count=1, flags=re.S)
    body = re.sub(r"```.*?```", "", body, flags=re.S)
    return {
        normalize(match.group(1))
        for match in re.finditer(r"^#{1,6}\s+(.+?)\s*$", body, re.M)
    }


def anchor_matches_unit(anchor: dict[str, Any], unit: dict[str, Any]) -> bool:
    if anchor.get("source") != unit.get("source"):
        return False
    unit_start = timestamp_seconds(unit.get("start"))
    unit_end = timestamp_seconds(unit.get("end"))
    if unit_start is None and unit_end is None:
        return True
    if unit_start is None or unit_end is None or unit_end <= unit_start:
        return False
    anchor_start = timestamp_seconds(anchor.get("start"))
    anchor_end = timestamp_seconds(anchor.get("end"))
    if anchor_start is None or anchor_end is None:
        return False
    if anchor_end == anchor_start:
        return unit_start <= anchor_start <= unit_end
    return anchor_end > unit_start and anchor_start < unit_end


def check_coverage_manifest(
    path: Path,
    anchors: list[dict[str, Any]],
    headings: set[str],
    errors: list[str],
) -> dict[str, int]:
    summary = {
        "expected": 0,
        "included": 0,
        "deduplicated": 0,
        "excluded": 0,
        "teaching_units": 0,
    }
    if not path.is_file():
        errors.append(f"missing coverage manifest: {path}")
        return summary
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"coverage manifest is invalid: {exc}")
        return summary
    if not isinstance(data, dict):
        errors.append("coverage manifest root must be an object")
        return summary

    expected_items = data.get("expected_units")
    coverage_items = data.get("coverage")
    teaching_items = data.get("teaching_units")
    if not isinstance(expected_items, list) or not expected_items:
        errors.append("coverage manifest expected_units must be a non-empty list")
        expected_items = []
    if not isinstance(coverage_items, list):
        errors.append("coverage manifest coverage must be a list")
        coverage_items = []
    if not isinstance(teaching_items, list) or not teaching_items:
        errors.append("coverage manifest teaching_units must be a non-empty list")
        teaching_items = []

    expected_by_id: dict[str, dict[str, Any]] = {}
    for index, unit in enumerate(expected_items, start=1):
        if not isinstance(unit, dict):
            errors.append(f"expected unit {index} must be an object")
            continue
        unit_id = unit.get("unit_id")
        source = unit.get("source")
        if not isinstance(unit_id, str) or not unit_id.strip():
            errors.append(f"expected unit {index} has no valid unit_id")
            continue
        if unit_id in expected_by_id:
            errors.append(f"coverage manifest repeats unit_id: {unit_id}")
            continue
        if not isinstance(source, str) or not source.strip():
            errors.append(f"expected unit {unit_id} has no valid source")
        has_start = "start" in unit
        has_end = "end" in unit
        if has_start != has_end:
            errors.append(f"expected unit {unit_id} must provide both start and end")
        elif has_start and (
            timestamp_seconds(unit.get("start")) is None
            or timestamp_seconds(unit.get("end")) is None
            or timestamp_seconds(unit["end"]) <= timestamp_seconds(unit["start"])
        ):
            errors.append(f"expected unit {unit_id} has an invalid time range")
        expected_by_id[unit_id] = unit
    summary["expected"] = len(expected_by_id)

    units_by_source: dict[str, list[dict[str, Any]]] = {}
    for unit in expected_by_id.values():
        source = unit.get("source")
        if isinstance(source, str) and source.strip():
            units_by_source.setdefault(source, []).append(unit)
    for source, source_units in units_by_source.items():
        if len(source_units) < 2:
            continue
        ranges: list[tuple[float, float, str]] = []
        for unit in source_units:
            start = timestamp_seconds(unit.get("start"))
            end = timestamp_seconds(unit.get("end"))
            if start is None or end is None or end <= start:
                errors.append(
                    f"repeated source {source} requires a valid range for unit "
                    f"{unit['unit_id']}"
                )
                continue
            ranges.append((start, end, unit["unit_id"]))
        ranges.sort()
        for previous, current in zip(ranges, ranges[1:]):
            if current[0] < previous[1]:
                errors.append(
                    f"repeated source {source} has overlapping ranges for units "
                    f"{previous[2]} and {current[2]}"
                )

    coverage_by_id: dict[str, dict[str, Any]] = {}
    for index, item in enumerate(coverage_items, start=1):
        if not isinstance(item, dict):
            errors.append(f"coverage item {index} must be an object")
            continue
        unit_id = item.get("unit_id")
        if not isinstance(unit_id, str) or not unit_id.strip():
            errors.append(f"coverage item {index} has no valid unit_id")
            continue
        if unit_id in coverage_by_id:
            errors.append(f"coverage manifest repeats coverage for unit: {unit_id}")
            continue
        coverage_by_id[unit_id] = item

    expected_ids = set(expected_by_id)
    for unit_id in sorted(expected_ids - set(coverage_by_id)):
        errors.append(f"coverage manifest does not account for expected unit: {unit_id}")
    for unit_id in sorted(set(coverage_by_id) - expected_ids):
        errors.append(f"coverage manifest contains unexpected unit: {unit_id}")

    teaching_by_id: dict[str, dict[str, Any]] = {}
    normalized_headings = {normalize(heading) for heading in headings}
    for index, item in enumerate(teaching_items, start=1):
        if not isinstance(item, dict):
            errors.append(f"teaching unit {index} must be an object")
            continue
        teaching_id = item.get("teaching_id")
        if not isinstance(teaching_id, str) or not teaching_id.strip():
            errors.append(f"teaching unit {index} has no valid teaching_id")
            continue
        if teaching_id in teaching_by_id:
            errors.append(f"coverage manifest repeats teaching_id: {teaching_id}")
            continue
        chapter = item.get("chapter")
        if not isinstance(chapter, str) or normalize(chapter) not in normalized_headings:
            errors.append(
                f"teaching unit {teaching_id} chapter is not a Markdown heading: {chapter}"
            )
        source_units = item.get("source_units")
        if not isinstance(source_units, list) or not source_units or not all(
            isinstance(unit_id, str) and unit_id.strip() for unit_id in source_units
        ):
            errors.append(f"teaching unit {teaching_id} must list source_units")
            source_units = []
        teaching_by_id[teaching_id] = {**item, "source_units": source_units}
        for unit_id in source_units:
            if unit_id not in expected_by_id:
                errors.append(
                    f"teaching unit {teaching_id} references unknown unit: {unit_id}"
                )
    summary["teaching_units"] = len(teaching_by_id)

    for unit_id, item in coverage_by_id.items():
        status = item.get("status")
        if not isinstance(status, str) or status not in COVERAGE_STATUSES:
            errors.append(
                f"coverage unit {unit_id} has invalid status: {status}; "
                f"expected one of {', '.join(sorted(COVERAGE_STATUSES))}"
            )
            continue
        summary[status] += 1
        if unit_id not in expected_by_id:
            continue
        if status == "included":
            chapters = item.get("chapters")
            if not isinstance(chapters, list) or not chapters or not all(
                isinstance(chapter, str) and chapter.strip() for chapter in chapters
            ):
                errors.append(f"included unit {unit_id} must name chapters")
                chapters = []
            for chapter in chapters:
                if normalize(chapter) not in normalized_headings:
                    errors.append(
                        f"included unit {unit_id} chapter is not a Markdown heading: "
                        f"{chapter}"
                    )
            teaching_ids = item.get("teaching_units")
            if not isinstance(teaching_ids, list) or not teaching_ids or not all(
                isinstance(teaching_id, str) and teaching_id.strip()
                for teaching_id in teaching_ids
            ):
                errors.append(f"included unit {unit_id} must name teaching_units")
                teaching_ids = []
            for teaching_id in teaching_ids:
                teaching = teaching_by_id.get(teaching_id)
                if teaching is None:
                    errors.append(
                        f"included unit {unit_id} references unknown teaching unit: "
                        f"{teaching_id}"
                    )
                elif unit_id not in teaching.get("source_units", []):
                    errors.append(
                        f"teaching unit {teaching_id} does not map back to source unit "
                        f"{unit_id}"
                    )
            if not any(
                anchor_matches_unit(anchor, expected_by_id[unit_id])
                for anchor in anchors
            ):
                errors.append(
                    f"included unit {unit_id} has no Markdown source anchor in its "
                    "source range"
                )
        elif status == "deduplicated":
            destination = item.get("destination_unit")
            target = coverage_by_id.get(destination) if isinstance(destination, str) else None
            if target is None or target.get("status") != "included":
                errors.append(
                    f"deduplicated unit {unit_id} must target an included "
                    "destination_unit"
                )
            if not isinstance(item.get("reason"), str) or not item["reason"].strip():
                errors.append(f"deduplicated unit {unit_id} must explain the reason")
        elif not isinstance(item.get("reason"), str) or not item["reason"].strip():
            errors.append(f"excluded unit {unit_id} must explain the reason")

    for teaching_id, teaching in teaching_by_id.items():
        source_units = teaching.get("source_units")
        if not isinstance(source_units, list):
            continue
        included_sources = 0
        for unit_id in source_units:
            coverage = coverage_by_id.get(unit_id)
            if coverage is not None and coverage.get("status") == "included":
                included_sources += 1
                mapped_teaching_ids = coverage.get("teaching_units")
                if not isinstance(mapped_teaching_ids, list):
                    mapped_teaching_ids = []
                if teaching_id not in mapped_teaching_ids:
                    errors.append(
                        f"included unit {unit_id} does not map back to teaching unit "
                        f"{teaching_id}"
                    )
        if included_sources == 0:
            errors.append(f"teaching unit {teaching_id} has no included source unit")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate a Video_Analyze learning package."
    )
    parser.add_argument("--markdown", required=True, type=Path)
    parser.add_argument("--html", required=True, type=Path)
    parser.add_argument("--pdf", required=True, type=Path)
    parser.add_argument("--require-anchors", action="store_true")
    parser.add_argument("--coverage-manifest", type=Path)
    parser.add_argument("--require-coverage-manifest", action="store_true")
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
    valid_anchors = [item for item in parsed_anchors if item is not None]
    anchored_sources = {
        item["source"]
        for item in valid_anchors
        if isinstance(item.get("source"), str)
    }
    coverage = None
    if args.require_coverage_manifest and args.coverage_manifest is None:
        errors.append("extended course validation requires --coverage-manifest")
    if args.coverage_manifest is not None:
        coverage = check_coverage_manifest(
            args.coverage_manifest,
            valid_anchors,
            markdown_headings(markdown),
            errors,
        )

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

    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise SystemExit(
            "Missing PDF validation dependency. Use the Codex bundled Python runtime "
            "or install pypdf."
        ) from exc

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
        "anchors": len(valid_anchors),
        "anchored_sources": sorted(anchored_sources),
        "coverage": coverage,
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

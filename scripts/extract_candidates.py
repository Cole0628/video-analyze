from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

try:
    from PIL import Image, ImageChops, ImageStat
except ImportError as exc:
    raise SystemExit(
        "Missing image dependency. Use the Codex bundled Python runtime "
        "or install Pillow."
    ) from exc


PRIORITY = {"manual": 0, "transcript": 1, "scene": 2, "periodic": 3}


def run(command: list[str]) -> None:
    subprocess.run(command, check=True)


def format_time(seconds: float) -> str:
    millis = max(0, round(seconds * 1000))
    hours, millis = divmod(millis, 3_600_000)
    minutes, millis = divmod(millis, 60_000)
    secs, millis = divmod(millis, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"


def parse_frame_time(path: Path) -> float:
    match = re.search(r"_(\d+)\.jpg$", path.name)
    if not match:
        raise ValueError(f"Cannot parse timestamp from {path.name}")
    return int(match.group(1)) / 1000.0


def extract_timed_frames(
    ffmpeg: str, video: Path, output_dir: Path, kind: str, expression: str
) -> list[dict[str, Any]]:
    output_dir.mkdir(parents=True, exist_ok=True)
    pattern = output_dir / f"{kind}_%012d.jpg"
    run(
        [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(video),
            "-vf",
            f"{expression},settb=1/1000",
            "-fps_mode",
            "vfr",
            "-frame_pts",
            "1",
            "-enc_time_base",
            "1/1000",
            "-q:v",
            "2",
            "-y",
            str(pattern),
        ]
    )
    return [
        {
            "time": parse_frame_time(path),
            "kind": kind,
            "label": f"{kind} candidate",
            "source_file": path,
        }
        for path in sorted(output_dir.glob(f"{kind}_*.jpg"))
    ]


def load_keywords(args: argparse.Namespace) -> list[str]:
    values = [value.strip() for value in args.keyword if value.strip()]
    if args.keyword_file:
        values.extend(
            line.strip()
            for line in args.keyword_file.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        )
    return sorted(set(values), key=str.casefold)


def load_transcript_markers(path: Path | None, keywords: list[str]) -> list[dict[str, Any]]:
    if not path or not keywords:
        return []
    markers: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            record = json.loads(line)
            text = str(record.get("text", "")).strip()
            lowered = text.casefold()
            hits = [keyword for keyword in keywords if keyword.casefold() in lowered]
            if not hits:
                continue
            start = float(record["start"])
            end = float(record.get("end", start + 1))
            markers.append(
                {
                    "time": start + min(0.6, max(0.0, (end - start) / 2)),
                    "kind": "transcript",
                    "label": ", ".join(hits),
                    "transcript": text,
                    "line": line_number,
                }
            )
    return markers


def load_manual_markers(path: Path | None) -> list[dict[str, Any]]:
    if not path:
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("markers JSON must be a list")
    markers: list[dict[str, Any]] = []
    for index, item in enumerate(data):
        if not isinstance(item, dict) or "time" not in item:
            raise ValueError(f"invalid marker at index {index}")
        markers.append(
            {
                "time": float(item["time"]),
                "kind": "manual",
                "label": str(item.get("label", f"manual marker {index + 1}")),
            }
        )
    return markers


def cluster(items: list[dict[str, Any]], tolerance: float) -> list[dict[str, Any]]:
    groups: list[list[dict[str, Any]]] = []
    for item in sorted(items, key=lambda value: float(value["time"])):
        if not groups or float(item["time"]) - float(groups[-1][-1]["time"]) > tolerance:
            groups.append([item])
        else:
            groups[-1].append(item)

    results: list[dict[str, Any]] = []
    for group in groups:
        representative = min(group, key=lambda value: PRIORITY[value["kind"]])
        results.append(
            {
                "time": float(representative["time"]),
                "representative": representative,
                "origins": sorted({value["kind"] for value in group}),
                "labels": sorted({value["label"] for value in group}),
                "transcript_hits": [
                    value["transcript"] for value in group if value.get("transcript")
                ],
            }
        )
    return results


def cap_candidates(items: list[dict[str, Any]], maximum: int) -> list[dict[str, Any]]:
    if len(items) <= maximum:
        return items
    protected = [
        item
        for item in items
        if "manual" in item["origins"] or "transcript" in item["origins"]
    ]
    protected_ids = {id(item) for item in protected}
    remaining = [item for item in items if id(item) not in protected_ids]
    slots = max(0, maximum - len(protected))
    sampled: list[dict[str, Any]] = []
    if slots and remaining:
        if slots == 1:
            sampled = [remaining[len(remaining) // 2]]
        else:
            indices = {
                round(index * (len(remaining) - 1) / (slots - 1))
                for index in range(slots)
            }
            sampled = [remaining[index] for index in sorted(indices)]
    return sorted((protected + sampled)[:maximum], key=lambda value: value["time"])


def extract_exact(ffmpeg: str, video: Path, seconds: float, target: Path) -> None:
    run(
        [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            f"{seconds:.3f}",
            "-i",
            str(video),
            "-frames:v",
            "1",
            "-q:v",
            "2",
            "-y",
            str(target),
        ]
    )


def similarity(left: Path, right: Path) -> float:
    with Image.open(left) as a, Image.open(right) as b:
        a = a.convert("RGB").resize((320, 180), Image.Resampling.BILINEAR)
        b = b.convert("RGB").resize((320, 180), Image.Resampling.BILINEAR)
        diff = ImageChops.difference(a, b)
        mean = sum(ImageStat.Stat(diff).mean) / 3
    return max(0.0, 1.0 - mean / 255.0)


def deduplicate(
    manifest: list[dict[str, Any]], candidates_dir: Path, threshold: float
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    kept: list[dict[str, Any]] = []
    dropped: list[dict[str, Any]] = []
    for item in manifest:
        if not kept:
            kept.append(item)
            continue
        previous = kept[-1]
        score = similarity(
            candidates_dir / previous["file"], candidates_dir / item["file"]
        )
        if score < threshold:
            kept.append(item)
            continue
        previous_priority = min(PRIORITY[kind] for kind in previous["origins"])
        current_priority = min(PRIORITY[kind] for kind in item["origins"])
        if current_priority < previous_priority:
            (candidates_dir / previous["file"]).unlink()
            previous["dropped_reason"] = f"near-duplicate similarity={score:.5f}"
            dropped.append(previous)
            kept[-1] = item
        else:
            (candidates_dir / item["file"]).unlink()
            item["dropped_reason"] = f"near-duplicate similarity={score:.5f}"
            dropped.append(item)
    for index, item in enumerate(kept, start=1):
        item["id"] = f"candidate-{index:04d}"
    return kept, dropped


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract timestamped instructional screenshot candidates."
    )
    parser.add_argument("video", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--transcript-jsonl", type=Path)
    parser.add_argument("--keyword", action="append", default=[])
    parser.add_argument("--keyword-file", type=Path)
    parser.add_argument("--markers-json", type=Path)
    parser.add_argument("--scene-threshold", type=float, default=0.30)
    parser.add_argument("--periodic-seconds", type=float, default=60.0)
    parser.add_argument("--cluster-seconds", type=float, default=1.5)
    parser.add_argument("--similarity-threshold", type=float, default=0.985)
    parser.add_argument("--max-candidates", type=int, default=240)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()

    if not args.video.is_file():
        raise SystemExit(f"video not found: {args.video}")
    if not shutil.which(args.ffmpeg):
        raise SystemExit(f"ffmpeg not found: {args.ffmpeg}")
    if args.output_dir.exists() and any(args.output_dir.iterdir()):
        raise SystemExit(f"refusing to overwrite non-empty output: {args.output_dir}")

    scene_dir = args.output_dir / "raw_scene"
    periodic_dir = args.output_dir / "raw_periodic"
    candidates_dir = args.output_dir / "candidates"
    for directory in (scene_dir, periodic_dir, candidates_dir):
        directory.mkdir(parents=True, exist_ok=True)

    items = extract_timed_frames(
        args.ffmpeg,
        args.video,
        scene_dir,
        "scene",
        f"select='gt(scene,{args.scene_threshold})'",
    )
    items.extend(
        extract_timed_frames(
            args.ffmpeg,
            args.video,
            periodic_dir,
            "periodic",
            (
                "select='isnan(prev_selected_t)"
                f"+gte(t-prev_selected_t,{args.periodic_seconds})'"
            ),
        )
    )
    keywords = load_keywords(args)
    items.extend(load_transcript_markers(args.transcript_jsonl, keywords))
    items.extend(load_manual_markers(args.markers_json))

    clusters = cap_candidates(cluster(items, args.cluster_seconds), args.max_candidates)
    manifest: list[dict[str, Any]] = []
    for index, item in enumerate(clusters, start=1):
        seconds = float(item["time"])
        safe_time = format_time(seconds).replace(":", "-").replace(".", "-")
        filename = f"candidate_{index:04d}_{safe_time}.jpg"
        target = candidates_dir / filename
        source_file = item["representative"].get("source_file")
        if source_file:
            shutil.copy2(source_file, target)
        else:
            extract_exact(args.ffmpeg, args.video, seconds, target)
        manifest.append(
            {
                "id": f"candidate-{index:04d}",
                "timestamp_seconds": round(seconds, 3),
                "timestamp": format_time(seconds),
                "file": filename,
                "origins": item["origins"],
                "labels": item["labels"],
                "transcript_hits": item["transcript_hits"],
            }
        )

    manifest, dropped = deduplicate(
        manifest, candidates_dir, args.similarity_threshold
    )
    output = {
        "video": str(args.video.resolve()),
        "settings": {
            "scene_threshold": args.scene_threshold,
            "periodic_seconds": args.periodic_seconds,
            "cluster_seconds": args.cluster_seconds,
            "similarity_threshold": args.similarity_threshold,
            "max_candidates": args.max_candidates,
            "keywords": keywords,
        },
        "candidate_count": len(manifest),
        "dropped_near_duplicates": len(dropped),
        "candidates": manifest,
        "dropped": dropped,
    }
    manifest_path = args.output_dir / "candidate_manifest.json"
    manifest_path.write_text(
        json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        f"candidates={len(manifest)} dropped_near_duplicates={len(dropped)} "
        f"manifest={manifest_path}"
    )


if __name__ == "__main__":
    main()

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_package import check_coverage_manifest


class CoverageManifestTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)

    def write_manifest(self, payload: Any) -> Path:
        path = Path(self.temporary.name) / "coverage-manifest.json"
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        return path

    def anchor(self, source: str, start: str, end: str) -> dict[str, Any]:
        return {
            "source": source,
            "start": start,
            "end": end,
            "evidence": "transcript",
            "frames": [],
        }

    def complete_manifest(self) -> dict[str, Any]:
        return {
            "expected_units": [
                {
                    "unit_id": "p01",
                    "source": "course-video",
                    "start": "00:00:00",
                    "end": "00:10:00",
                },
                {
                    "unit_id": "p02",
                    "source": "course-video",
                    "start": "00:10:00",
                    "end": "00:20:00",
                },
                {"unit_id": "promo", "source": "course-promo"},
            ],
            "coverage": [
                {
                    "unit_id": "p01",
                    "status": "included",
                    "chapters": ["Story contract"],
                    "teaching_units": ["story-contract"],
                },
                {
                    "unit_id": "p02",
                    "status": "deduplicated",
                    "destination_unit": "p01",
                    "reason": "Repeats the same objective and demonstration.",
                },
                {
                    "unit_id": "promo",
                    "status": "excluded",
                    "reason": "Channel promotion with no instructional content.",
                },
            ],
            "teaching_units": [
                {
                    "teaching_id": "story-contract",
                    "chapter": "Story contract",
                    "source_units": ["p01"],
                }
            ],
        }

    def validate(
        self,
        payload: Any,
        anchors: list[dict[str, Any]] | None = None,
        headings: set[str] | None = None,
    ) -> tuple[dict[str, int], list[str]]:
        errors: list[str] = []
        summary = check_coverage_manifest(
            self.write_manifest(payload),
            anchors or [],
            headings or set(),
            errors,
        )
        return summary, errors

    def test_accepts_inclusion_deduplication_and_exclusion(self) -> None:
        summary, errors = self.validate(
            self.complete_manifest(),
            [self.anchor("course-video", "00:01:00", "00:02:00")],
            {"Story contract"},
        )

        self.assertEqual([], errors)
        self.assertEqual(
            {
                "expected": 3,
                "included": 1,
                "deduplicated": 1,
                "excluded": 1,
                "teaching_units": 1,
            },
            summary,
        )

    def test_allows_multiple_units_from_one_recording_when_ranges_differ(self) -> None:
        manifest = self.complete_manifest()
        manifest["coverage"][1] = {
            "unit_id": "p02",
            "status": "included",
            "chapters": ["Image generation"],
            "teaching_units": ["image-generation"],
        }
        manifest["teaching_units"].append(
            {
                "teaching_id": "image-generation",
                "chapter": "Image generation",
                "source_units": ["p02"],
            }
        )
        summary, errors = self.validate(
            manifest,
            [
                self.anchor("course-video", "00:01:00", "00:02:00"),
                self.anchor("course-video", "00:12:00", "00:13:00"),
            ],
            {"Story contract", "Image generation"},
        )

        self.assertEqual([], errors)
        self.assertEqual(2, summary["included"])
        self.assertEqual(2, summary["teaching_units"])

    def test_rejects_missing_unit_unanchored_inclusion_and_unknown_chapter(self) -> None:
        manifest = self.complete_manifest()
        manifest["coverage"] = manifest["coverage"][:2]
        summary, errors = self.validate(manifest, [], {"Different chapter"})

        self.assertEqual(3, summary["expected"])
        self.assertTrue(any("promo" in error and "account" in error for error in errors))
        self.assertTrue(any("p01" in error and "anchor" in error for error in errors))
        self.assertTrue(any("Story contract" in error and "heading" in error for error in errors))

    def test_rejects_self_referential_deduplication(self) -> None:
        manifest = self.complete_manifest()
        manifest["coverage"][1]["destination_unit"] = "p02"
        _, errors = self.validate(
            manifest,
            [self.anchor("course-video", "00:01:00", "00:02:00")],
            {"Story contract"},
        )

        self.assertTrue(any("p02" in error and "included" in error for error in errors))

    def test_rejects_empty_expected_unit_inventory(self) -> None:
        manifest = self.complete_manifest()
        manifest["expected_units"] = []
        _, errors = self.validate(manifest)

        self.assertTrue(any("expected_units" in error for error in errors))

    def test_reports_non_object_root_and_non_string_status_without_crashing(self) -> None:
        _, root_errors = self.validate([])
        manifest = self.complete_manifest()
        manifest["coverage"][0]["status"] = ["included"]
        _, status_errors = self.validate(manifest)

        self.assertTrue(any("root" in error for error in root_errors))
        self.assertTrue(any("status" in error for error in status_errors))

    def test_reports_non_list_nested_mappings_without_crashing(self) -> None:
        invalid_coverage = self.complete_manifest()
        invalid_coverage["coverage"][0]["teaching_units"] = 7
        _, coverage_errors = self.validate(
            invalid_coverage,
            [self.anchor("course-video", "00:01:00", "00:02:00")],
            {"Story contract"},
        )
        invalid_teaching = self.complete_manifest()
        invalid_teaching["teaching_units"][0]["source_units"] = 7
        _, teaching_errors = self.validate(
            invalid_teaching,
            [self.anchor("course-video", "00:01:00", "00:02:00")],
            {"Story contract"},
        )

        self.assertTrue(any("teaching_units" in error for error in coverage_errors))
        self.assertTrue(any("source_units" in error for error in teaching_errors))

    def test_repeated_recording_source_requires_distinct_non_overlapping_ranges(self) -> None:
        manifest = self.complete_manifest()
        del manifest["expected_units"][0]["start"]
        del manifest["expected_units"][0]["end"]
        manifest["expected_units"][1]["start"] = "00:05:00"
        manifest["expected_units"][1]["end"] = "00:15:00"

        _, errors = self.validate(manifest)

        self.assertTrue(any("course-video" in error and "range" in error for error in errors))


if __name__ == "__main__":
    unittest.main()

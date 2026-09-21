"""Regression tests for automatic parser provenance and quality sidecars."""

from __future__ import annotations

import copy
import fcntl
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest


SNAPSHOT_ROOT = Path(__file__).resolve().parents[2]
for root in (
    SNAPSHOT_ROOT / "tools",
    SNAPSHOT_ROOT / "modified_tree" / "datasets",
    SNAPSHOT_ROOT / "modified_tree" / "common" / "data_utils",
):
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))

from export_humanml3d_text_events import _serialize_events, export_dataset  # noqa: E402
from newproj.data.motion_event_parser import parse_motion_text_events  # noqa: E402
from text_event_quality_policy import (  # noqa: E402
    build_quality_record,
    validate_quality_record,
)
from validate_text_event_quality_sidecar import validate_files  # noqa: E402


class TextEventQualityPolicyTest(unittest.TestCase):
    """Cover semantic/provenance separation and strict mask invariants."""

    def _record(self, caption: str):
        _, raw_events = parse_motion_text_events(
            caption,
            open_vocab=True,
            use_caption_nlp=True,
        )
        events, parallel_groups = _serialize_events(raw_events)
        semantic = {
            "schema_version": "humanml3d.text_events.v1",
            "record_id": "humanml3d:v1:test:l000",
            "caption": caption,
            "events": events,
            "parallel_groups": parallel_groups,
        }
        return semantic, raw_events

    def test_default_serialization_excludes_provenance(self):
        _, events = parse_motion_text_events(
            "a person raises the right hand",
            open_vocab=True,
            use_caption_nlp=True,
        )
        semantic = events[0].to_dict()
        enriched = events[0].to_dict(include_provenance=True)
        self.assertNotIn("verb_source", semantic)
        self.assertIn("verb_source", enriched)
        self.assertEqual(enriched["verb_source"], events[0].verb_source)
        self.assertEqual(events[0].provenance_dict()["parts_source"], events[0].parts_source)

    def test_sidecar_is_caption_free_hash_bound_and_conservative(self):
        semantic, raw_events = self._record(
            "a person raises the right hand, then walks forward"
        )
        quality = build_quality_record(semantic, raw_events)
        validate_quality_record(semantic, quality)

        encoded = json.dumps(quality, sort_keys=True)
        self.assertNotIn("a person raises", encoded)
        self.assertNotIn("parts_hint", encoded)
        self.assertNotIn("slots", encoded)
        self.assertEqual(
            [event["event_id"] for event in quality["events"]],
            [event["event_id"] for event in semantic["events"]],
        )
        self.assertEqual(quality["numeric_confidence_status"], "not_calibrated")
        self.assertTrue(quality["events"][0]["train_mask"]["parts"])
        self.assertFalse(quality["events"][1]["train_mask"]["parts"])

    def test_modifier_action_source_count_and_hash_tampering_are_rejected(self):
        caption = "they swing the right arm in a punching motion"
        semantic, raw_events = self._record(caption)
        quality = build_quality_record(semantic, raw_events)
        self.assertEqual(
            quality["events"][0]["field_source"]["modifier_actions"],
            ["lexical_token"],
        )
        self.assertFalse(quality["inventory_train_mask"])
        self.assertFalse(quality["events"][0]["train_mask"]["modifier_actions"])
        self.assertIn("modifier_action_role_unreviewed", quality["inventory_flags"])

        tampered = copy.deepcopy(quality)
        tampered["semantic_record_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "record hash mismatch"):
            validate_quality_record(semantic, tampered)

        tampered = copy.deepcopy(quality)
        tampered["inventory_train_mask"] = True
        with self.assertRaisesRegex(ValueError, "strict inventory"):
            validate_quality_record(semantic, tampered)

        tampered = copy.deepcopy(quality)
        tampered["events"][0]["field_source"]["modifier_actions"] = []
        with self.assertRaisesRegex(ValueError, "do not match"):
            validate_quality_record(semantic, tampered)

        raw_events[0].modifier_action_sources.clear()
        with self.assertRaisesRegex(ValueError, "modifier action count mismatch"):
            build_quality_record(semantic, raw_events)

    def test_exporter_writes_a_valid_paired_sidecar(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            texts = root / "texts"
            texts.mkdir()
            (texts / "000001.txt").write_text(
                "a person walks forward\n"
                "they swing the right arm in a punching motion\n",
                encoding="utf-8",
            )
            events = root / "events.jsonl"
            manifest = root / "events.manifest.json"
            quality = root / "quality.jsonl"
            quality_manifest = root / "quality.manifest.json"
            export_dataset(
                texts_dir=texts,
                output_path=events,
                manifest_path=manifest,
                quality_output_path=quality,
                quality_manifest_path=quality_manifest,
                open_vocab=True,
                use_caption_nlp=True,
                dataset_version="v1",
                limit=None,
                force=False,
            )
            self.assertEqual(
                validate_files(events, quality, quality_manifest),
                {"records": 2, "events": 2},
            )

    def test_exporter_rejects_a_concurrent_writer(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            texts = root / "texts"
            texts.mkdir()
            (texts / "000001.txt").write_text("a person walks\n", encoding="utf-8")
            lock_fd = os.open(root, os.O_RDONLY)
            try:
                fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                with self.assertRaisesRegex(RuntimeError, "Another export is writing"):
                    export_dataset(
                        texts_dir=texts,
                        output_path=root / "events.jsonl",
                        manifest_path=root / "events.manifest.json",
                        open_vocab=True,
                        use_caption_nlp=True,
                        dataset_version="v1",
                        limit=None,
                        force=False,
                    )
            finally:
                os.close(lock_fd)


if __name__ == "__main__":
    unittest.main()

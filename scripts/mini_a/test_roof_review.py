"""Offline regression checks. No inference, client files or remote services."""
import unittest
import test_fewshot_pipeline as fixtures
import build_fewshot_teaching as builder
import fewshot_engine as engine


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.FewshotPipelineTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.tearDown)
        self.root = self.fixture.root
        self.rows = self.fixture.complete_reviews()
        for row in self.rows:
            row["extracted_fields"]["review_disposition"] = "approved"

    def records(self):
        return builder.build_teaching_records(self.rows, set())

    def selected(self, records):
        target = dict(job_ref="1000-26", source_path="fresh.jpg", source_sha256="fresh")
        return [r["review_photo_number"] for r in engine.select_approved_examples(target, records, self.root)]

    def test_dispositions(self):
        fields = self.rows[0]["extracted_fields"]
        for status in ("rejected", "pending", "superseded", None):
            with self.subTest(status=status):
                fields["review_disposition"] = status
                self.assertNotIn(1, self.selected(self.records()))
        fields["review_disposition"] = "approved"
        self.assertIn(1, self.selected(self.records()))

    def test_outer_cannot_reverse_rejection(self):
        self.rows[0]["extracted_fields"]["review_disposition"] = "rejected"
        self.rows[0]["review_disposition"] = "approved"
        self.assertNotIn(1, self.selected(self.records()))

    def test_old_export_cannot_bypass(self):
        records = self.records()
        records[0].pop("approval_basis", None)
        self.assertNotIn(1, self.selected(records))

    def test_competing_reviews(self):
        self.rows[1]["extracted_fields"]["photo_path"] = self.rows[0]["extracted_fields"]["photo_path"]
        records = self.records()
        self.assertEqual(len(records), 40)
        self.assertFalse(any(r["reader_example_eligible"] for r in records[:2]))

    def test_same_job_is_only_a_photo_holdout(self):
        self.fixture.make_photo("new.jpg", b"fresh")
        notes = [dict(path="new.jpg", job="1000-26", tags=["moss"])]
        candidate = engine.select_unseen_notes(notes, self.root, self.records(), set(), 1, 1)[0]
        self.assertTrue(engine.select_approved_examples(candidate, self.records(), self.root))
        self.assertEqual(candidate.get("holdout_unit"), "photo")

    def test_duplicate_bytes(self):
        notes = []
        for name in ("a.jpg", "b.jpg"):
            self.fixture.make_photo(name, b"same")
            notes.append(dict(path=name, tags=["moss"]))
        with self.assertRaises(engine.RunLimitError):
            engine.select_unseen_notes(notes, self.root, self.records(), set(), 2, 1)

import unittest
from roof_eval import freeze, score, STAGES, RISKS


def example():
    manifest = [dict(case_id=str(i), site_id=f"roof{i}", photo_hashes=[f"image{i}"],
                     sequence_ids=[f"sequence{i}"], split=split, reference_version="v1")
                for i, split in enumerate(("teach", "dev", "dev", "sealed"))]
    run = dict(run_id="trial", model_version="synthetic", prompt_version="p1",
               grader_version="g1", split="dev", manifest_sha256=freeze(manifest), grades=[])
    for cid in ("1", "2"):
        grade = {key: True for key in STAGES}
        grade.update({key: False for key in RISKS})
        grade.update(case_id=cid, serious_present=cid == "1")
        run["grades"].append(grade)
    run["grades"][0].update(observations=False, advice=False, serious_miss=True)
    return manifest, run


class EvaluationTests(unittest.TestCase):
    def test_with_verified_observations(self):
        metrics = score(*example())["metrics"]
        self.assertEqual(metrics["advice"]["percent"], 50)
        self.assertEqual(metrics["advice_given_facts"]["percent"], 100)
        self.assertEqual(metrics["serious_miss"]["denominator"], 1)
        self.assertEqual(metrics["unsupported_claim"]["count"], 0)

    def test_overlap_before_grading(self):
        for key in ("site_id", "photo_hashes", "sequence_ids"):
            manifest, _ = example()
            manifest[3][key] = manifest[0][key]
            with self.assertRaisesRegex(ValueError, "overlap"):
                freeze(manifest)

    def test_missing_site(self):
        manifest, _ = example()
        manifest[2]["site_id"] = "unknown"
        with self.assertRaisesRegex(ValueError, "unresolved"):
            freeze(manifest)

    def test_sealed_or_repeated_or_incomplete(self):
        for ids in (["1", "3"], ["1", "1"], ["1"]):
            manifest, run = example()
            run["grades"] = [dict(run["grades"][0], case_id=i) for i in ids]
            with self.assertRaises(ValueError):
                score(manifest, run)

    def test_changed_reference(self):
        manifest, run = example()
        manifest[1]["reference_version"] = "v2"
        with self.assertRaisesRegex(ValueError, "changed"):
            score(manifest, run)

    def test_grade_type(self):
        manifest, run = example()
        run["grades"][0]["advice"] = "false"
        with self.assertRaisesRegex(ValueError, "boolean"):
            score(manifest, run)

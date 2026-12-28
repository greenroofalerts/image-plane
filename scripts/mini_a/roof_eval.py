"""Offline scoring of independently graded roof cases. No model or network."""
import argparse
import hashlib
import json
from pathlib import Path

STAGES = ("photo_type", "observations", "advice", "advice_given_facts",
          "report_given_decision", "uncertainty")
RISKS = ("serious_miss", "unsupported_claim")


def require(value, message):
    if not value:
        raise ValueError(message)


def identifier(value):
    return isinstance(value, str) and value == value.strip() and value.lower() not in (
        "", "unknown", "none", "n/a", "unresolved", "null", "?")


def freeze(manifest):
    """Check the supplied inventory. Identity resolution happens upstream."""
    groups = {}
    cases = set()
    splits = set()
    for case in manifest:
        split = case["split"]
        require(split in ("teach", "dev", "sealed"), "invalid split")
        splits.add(split)
        cid = case["case_id"]
        require(identifier(cid) and cid not in cases, "missing or repeated case")
        cases.add(cid)
        for field in ("site_id", "photo_hashes", "sequence_ids"):
            values = [case[field]] if field == "site_id" else case[field]
            require(isinstance(values, list) and values, "missing " + field)
            for value in values:
                require(identifier(value), "unresolved " + field)
                key = (field, value.casefold())
                require(groups.setdefault(key, split) == split, "split overlap in " + field)
        require(identifier(case["reference_version"]), "missing reference version")
    require(splits == {"teach", "dev", "sealed"}, "need all three splits")
    data = json.dumps(sorted(manifest, key=lambda c: c["case_id"]),
                      sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def score(manifest, run):
    digest = freeze(manifest)
    require(run["manifest_sha256"] == digest, "reference inventory changed")
    split = run["split"]
    require(split in ("dev", "sealed"), "cannot assess teaching cases")
    for key in ("run_id", "model_version", "prompt_version", "grader_version"):
        require(identifier(run[key]), "missing " + key)
    expected = {c["case_id"] for c in manifest if c["split"] == split}
    sums = {k: [0, 0] for k in STAGES + RISKS}
    for row in run["grades"]:
        cid = row["case_id"]
        require(cid in expected, "duplicate or unexpected grade")
        expected.remove(cid)
        for key, counts in sums.items():
            flag = row[key]
            require(type(flag) is bool, "need a boolean grade for " + key)
            if key == "serious_miss":
                require(type(row["serious_present"]) is bool, "missing severity")
                if not row["serious_present"]:
                    require(not flag, "miss without a serious defect")
                    continue
            counts[0] += int(flag)
            counts[1] += 1
    require(not expected, "missing grades")
    return {"manifest_sha256": digest, "split": split, "run_id": run["run_id"],
            "model_version": run["model_version"], "prompt_version": run["prompt_version"],
            "grader_version": run["grader_version"], "cases": len(run["grades"]),
            "metrics": {k: dict(count=a, denominator=b, percent=round(100*a/b, 2) if b else None)
                        for k, (a, b) in sums.items()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("run", type=Path, nargs="?")
    args = parser.parse_args()
    inventory = json.loads(args.inventory.read_text())
    print(json.dumps(score(inventory, json.loads(args.run.read_text()))
                     if args.run else freeze(inventory), indent=2))

# Roof expert evaluation (review branch only)

Run from scripts/mini_a with Python 3.9+. No dependencies, model calls or writes to live records are required for these checks.

    python3 -m unittest -q test_fewshot_pipeline test_roof_review test_roof_eval
    python3 roof_eval.py inventory.json
    python3 roof_eval.py inventory.json run.json

The two JSON files are synthetic examples only. They illustrate one wrong observation followed by wrong advice that recovers with verified facts. Percentages describe cases, never numbers of individual photos. Do not compare with a nightly photo classifier or pool repeated runs.

## Corrections

The August importer still requires 40 numbered rows. It retains all records. Only explicit approved review dispositions qualify for teaching. Rebuild eligible exports from the original reviews before use. Missing dispositions, including batch-only approvals, stay held until the original approval convention is confirmed. Do not bulk mark them approved. Conflicting summaries or job identities on identical bytes hold the group. This conservative policy may hold the entire August batch. Preserve all versions and record the ruling, source ID, file digest and superseded ID locally. To check next use, compare the teaching_id with example_ids on the next eligible development result. A retrieval alone cannot establish better advice.

## Independent case evaluation

Keep the small same-job photo exercise for development only. Before inference, prepare the complete local inventory of teaching, development and sealed cases including all linked visits, dictations, reports and camera sequences. Assign one canonical physical site ID per case after resolving aliases. Supply each photo digest and human-reviewed near-duplicate/sequence group. The example uses abbreviated synthetic identifiers. Freeze checks supplied identifiers for overlap. It cannot discover missing records, match aliases, detect similar images or enforce file permissions. Keep sealed material inaccessible to the teaching process. Record the printed inventory digest separately before scoring. Changes to any reference require a new version. Do not rescore an edited test as if unchanged.

For each case use a fixed decision date, the evidence available then and a separately agreed answer. Keep later outcomes for independent review. With the same model and instructions, grade saved outputs using these boolean fields. An independent reviewer should grade blind to model identity. Missing assessments block scoring.

* photo_type requires correct classification of the designated primary frame.
* observations requires the decision-relevant visible facts, without invented measurements.
* advice requires the agreed action and urgency from the original inputs.
* advice_given_facts repeats that judgement with independently verified observations.
* report_given_decision tests whether the report preserves a supplied decision, scope and uncertainty.
* uncertainty requires appropriate limits and requests for further evidence when needed.
* serious_present records a serious reference defect. serious_miss counts misses only among those cases.
* unsupported_claim flags any unsupported factual assertion in the original advice.

Score one run per file with stable model, prompt and grading versions. Keep raw output and grade provenance locally. Compare paired runs on the same cases. No aggregate pass threshold is assumed. These tools check supplied grades and do not generate diagnoses, certify graders, train a model or connect to the portal.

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

## One correction, two development visits (29 December)

From scripts/mini_a run:

    python3 -m unittest -q test_fewshot_pipeline test_roof_review test_roof_eval test_lesson_replay
    python3 lesson_replay.py demo
    python3 lesson_replay.py demo --example

The demo is hand-authored, including both answers. No inference, fitting or
benefit is implied. It models a draft inferring installed irrigation from an
estimate. A different case has a dated installation record. A blanket answer
of unknown would fail that counterexample. Payment alone leaves a promised
report open. Correct photo type cannot cancel a wrong intervention.

For an offline comparison, keep records local. Use the example as the JSON
schema. The source is one approved teaching correction with ordered photo
selection IDs and versioned approval. Keep any additional teaching and
sealed inventory rows for overlap checks. Use exactly two development rows
on separate sites. Before seeing predictions, a reviewer sets the key and
evidence for each, using stable codes agreed for that comparison. Use
'unknown' for an explicitly unknown finding. Never give the packet to the
model. Do not include later information in visit evidence. The source and
two development rows need actual upstream receipts. Supply resolved
physical site and event IDs, lane names, confidence, authority decision,
and evidence of the full duty review. Mark coverage complete only after all
ten checks are accounted for. Keep unavailable or conflicting cases out.
The site and duty checks validate fields supplied by the caller, not receipt
authenticity, actual lane independence or live use. Preserve the original
ladder decisions. Resolve aliases using the existing Image Plane links
upstream. The original generic freeze function alone does not check receipts.

Remove before and after from each case, then freeze the references:

    python3 lesson_replay.py paired.json

Retain the printed digest separately. For existing matched saved predictions
only, add before and after back in. Use the same model, instructions, evidence
and independent grading vocabulary. Record actual lesson IDs retrieved.
Independently code each saved answer blind to phase. Preserve output IDs,
versions, grades and reviewer records locally. The tool does not verify
these controls or grade free text. Pass the original digest with --digest
to compare. Exact field differences are reported separately. Open duties
are compared as sets. A positive bounded result requires an original
transfer error and no remaining errors in either development answer.
Never treat it as proof of causation, generalisation or release readiness.

## Resume one historical visit

Use python3 visit_resume.py with no arguments for the starting check. Supply a private local packet path to resume and --digest with a previously retained reference digest for saved comparisons. HOLD exits 2. FREEZE and REVIEW are manual review points only. The command reads the supplied evidence anew each time. It never stores customer data or launches a worker.

Each teaching source and paired case needs identity.source equal to image_plane, allocation as an existing allocation receipt ID, billable_event matching the dated event ID, same_site_review referencing the canonical sister_refs and same-roof review, and ladder_trace referencing actual shared ladder invocation. These are packet fields. Do not change source manifests. Never backfill invented IDs. Older packets without receipts stay held. The two development sites must be distinct even within the same split. Return visits belong in a separate prior-history exercise.

Check receipts against original records independently. Strings can be fabricated. The tool checks internal consistency only. A missing portal link is irrelevant to this test. Portal issue 5 correction 8180713027 supersedes 8180392065.

Run python3 -m unittest -q from this directory including test_visit_resume. Use lesson_replay.py demo --example only for synthetic schema inspection. Do not use sample outputs as a baseline.

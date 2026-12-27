# Loop Proof v1

Add one fenced block to the PR description using an opening line of three tildes immediately followed by loop-proof and a closing line of three tildes. Inside put one JSON object. Refresh after every push. Never supply private data or tokens.

All changes require these fields.

- head is the full current PR head commit hash.
- kind is change for ordinary work or fix for any corrected failure.
- source names the actual input or requirement.
- outcome describes the observed result.
- verification identifies reproducible checks and an independent comparison.
- risk describes limitations and any real-world steps still open.
- For change, acceptance gives the acceptance test and its result.

For fix, also supply cause, escape, expected_failure and prevention as descriptions, test as the repository-relative path of the retained regression check, and red and green as integer Actions run IDs. Commit the failing test on the branch first. Verify the expected assertion failed, fix the defect on that branch without changing the test, and rerun the same regression workflow. Keep both revisions available. Use a separate regression workflow, never the proof check itself. The gate checks the results, order, ancestry, test retention and current head. If a required run is unavailable leave it open and describe the gap. Never misclassify a fix as ordinary work.

Use at least eight meaningful characters for description fields. The evidence job runs its own negative and positive controls before inspecting the PR. It cannot tell whether prose is true, whether an unrelated error caused the red run, or whether the suite executed that specific assertion. Review the failing and passing logs and the relevant user surface independently. No automated check substitutes for existing review, release or data handling controls.

Administrators should require Loop Proof evidence on protected branches alongside existing checks and require independent review of changes to tests and enforcement files. Verify this by observing a rejected invalid PR before recording enforcement. Until then this is advisory. Also check direct pushes, nested agent rules, local-only builds and clean sessions separately.

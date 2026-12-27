## Loop Proof and shift-left testing · v1

Apply at session start, handoff and completion, including automated work. Keep stricter project rules. Check the current source, outstanding failures and previous evidence before acting.

For each confirmed failure, save a safe reproducer, find why it escaped and add a lasting check at the earliest practical point. Run the check on the defective behaviour first. Verify it fails for the intended reason, then run the same check after the fix and rerun related cases. Preserve both results, the check and residual risks. A broken environment is not a reproduction. Repeat variable model tests on fixed cases and record counts. If automation is infeasible, demonstrate the manual control, log the gap and keep it open.

For completion claims, give PASS, FAIL or N/A with evidence for execution, real source, repeatability, completeness, independent verification, usability and any required external action. End with Loop proof achieved (YES or NO), Missing proof and Needed (JUDGEMENT, RELAY, ACCESS or NOTHING). Never claim a deployment, delivery or adoption from a commit. Preserve unfinished obligations across handoffs. Keep secrets and private evidence out of public logs.

For pull requests follow .github/LOOP_PROOF.md. No merge or deployment authority is granted here.

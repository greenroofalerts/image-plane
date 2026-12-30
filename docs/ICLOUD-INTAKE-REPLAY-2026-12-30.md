# Ref 248 | Intake verification, 30 December

Review branch only. No deployment, real photo transfer, customer access or MCP delivery demonstrated. No change to Grok, Photos originals or any scheduler.

## Reproduce offline

Use a clean checkout, Python 3.12, pytest, Pillow, zsh and /usr/bin/python3. Run the following from the repository root at each indicated revision.

```bash
PYTHONPATH=src python -m pytest -q tests/test_icloud*.py
```

- d05061d6e5f4750a6b828c4703ec5fb49717d228 introduced tests/test_icloud_receipts.py. Its six assertions failed locally. Failed or incomplete work returned success, --one allowed zero eligible rows, tee hid the command failure, mirror replay ignored missing identity and two summaries could share a filename. Earlier tests mainly inspected counters and bytes. The CLI, shell status, saved identity and summary history are now checked directly.
- 6493d256f2dcb95a5d86668dfab04f7b6d61c641 passed those six. Two older picture tests still failed on Linux without Apple sips.
- 01ff049aa508af3a97378dfe2de48220f794ad62 added a decoder-unavailable control. A matching candidate with no computed hash was wrongly admitted. The transfer test passed with fake SSH and rsync. It runs the real runner and SQLite selection and checks a delayed item, re-run, counts, destination bytes and identity.
- 86973774d11617fa7c6c7e5a0fef62b1d83b88f8 passed 39 tests. JPEG fallback when sips is absent. A failed comparison against a candidate now holds the item. This assumes valid exclusion indexes. It does not certify HEIC support or the historic index on Mini A.
- 68aed5c805f80233653daccb1d9ff0f8b57f1b5d adds the single-photo transfer check. Append tests/test_roof_photo_probe.py to the command. 40 passed locally and from a fresh fetch of the nine relevant source and test files on Linux. One dependency deprecation warning. No GitHub Actions red and green run IDs were obtained. Leave the proof gate open.

## Local operator acceptance

1. Inspect the running versions first. The stored LaunchAgent points to a deployed copy outside the Git checkout. Record its path match, current exit status, log times and newest summary locally. Check the Mini B export log and latest manifest independently. Exit zero on the old version and a historical COMPLETE file are insufficient. Check for failed or outdated runs at each boundary.
2. Confirm who refreshes Mini B originals. The checked-in 04:15 Mini A runner only consumes existing exports. The Mini B opener with --limit 1 selects the first eligible ID, which may already be checked. Do not use that as freshness proof. Compare the receipt reader route with Grok's answer before changing schedules. No shared cursor. Never run an unrestricted export as a probe.
3. For the isolated test, the approved local operator must have the same reviewed exporter and roof_photo_probe.py together on both Macs. The remote probe expects ~/image-plane/scripts/mini_b on Mini B, its existing Photos permissions and existing private SSH from Mini A. Confirm the default Photos library and both existing exclusion files match the deployment. Stop on mismatches. No passwords, credentials or new grants in scripts.
4. On Mini A the probe entry is scripts/mini_b/roof_photo_probe.py with role probe and one locally confirmed visible roof asset UUID. Its export role is invoked on Mini B. It requests just that original and companions, verifies the staged receipt and hashes on Mini A, checks local exclusions and identity, and requires a second pass to skip the single accepted item. It stores isolated evidence under icloud-roof-probe on Mini B and image-plane/incoming/roof-probe on Mini A. Do not point the regular collector at those directories. A repeat can reuse a checked original. Use an independently identified new asset to establish freshness.
5. Record only redacted counts, timestamp, version, actual host role, status and errors. After the isolated test require a newly taken permitted image on the normal route, a scheduled import without a manual kick, one searchable catalogue identity, the same permitted result in a second client, no receipt/private leak and a no-duplicate replay. Confirm Grok's next run separately. Revert the staged script selection if necessary, without deleting data. No automatic promotion, training or portal release.

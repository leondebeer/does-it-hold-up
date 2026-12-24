# Checking the working package

The assistant prepares the files and performs these checks for every working package. When access or software prevents a step, record the limit, the permitted starting point and the next action. Keep all results private. Package checks never determine claim scores.

## 1. Freeze the map

Confirm the [package history](package.md#choose-the-replication-folder) before testing. For the first package use `Replication/`. For a revision of a public release use `Updated replication/`. Check that the README and all links point to the same version. Apply the same tests to both kinds of package.

Before testing, save a private UTF-8 JSON manifest outside the staged bundle. Use one manifest per paper and package version. Match the claim IDs against the dated audit plan. The following fictional example maps one exhibit to its generating script and input.

```json
{
  "scope": "Main result from a prepared survey file",
  "main_claims": ["C1"],
  "versions": {"Python": "3.11.9", "numpy": "1.26.4"},
  "entry": "run.py",
  "scripts": {"run.py": ["analysis.py"], "analysis.py": []},
  "inputs": {"survey.csv": "external"},
  "support": ["README.md"],
  "outputs": {
    "table.csv": {
      "claims": ["C1"],
      "exhibit": "Table 1",
      "script": "analysis.py",
      "inputs": ["survey.csv"],
      "tolerance": {
        "keys": ["model", "term"],
        "columns": ["estimate"],
        "absolute": "1e-10",
        "reason": "Planned upper bound on floating-point noise in the fictional test."
      }
    }
  }
}
```

- Use relative paths with forward slashes. List the entry script and every supporting script with its direct script dependencies, including empty lists. Record the exact command and setup in the README. Give versions by runtime and import name.
- Mark each input `bundled` only after confirming permission to include and hash it. Mark separately obtained data `external`. Use a neutral filename in the manifest and document the access route privately. For simulations with no data use `"inputs": {}` and empty input lists on the outputs.
- List all other files under `support`, including the README. Map every expected output to an exhibit or claim location, script, inputs and one or more main claims. Paths in `outputs` are relative to each clean output folder. Keep saved exhibits outside those folders.
- Require exact file agreement. Where a numerical tolerance is defensible before seeing results, declare it only for affected UTF-8 CSV columns in the units of the estimates. Use unique, nonempty row keys, identical row and column order, finite values and exact agreement on labels, counts and all remaining fields. Omit the entire `tolerance` field for exact checks. Apply the [random procedure rules](evidence.md) separately. Save numerical plot data and inspect figures visually.

List manually checked notebooks and other study code in `scripts` in this manifest, even when the export handoff lists them in [`replication.manual`](package.md#manually-checked-files). The manifest describes how the package runs. The handoff records exactly which files the author has approved for inclusion.

## 2. Check the staged files

Use Python 3.10 or later from the skill folder. Replace the uppercase arguments with approved local paths. Verify that the files reside on a local disk. Use paths without parent traversal, links or Windows reparse points. The checker rejects UNC paths and Windows mapped drives. It cannot identify every remote mount or cloud-synced folder. Capture JSON in the private record outside the bundle and run folders. Filenames and hashes may be sensitive. Do not send uncleared output to an assistant.

```
python -B scripts/check_package.py MANIFEST.json PACKAGE
```

The script inventories the bundle, checks the declared dependency graph, hashes listed files, flags missing or unlisted files and external inputs found inside, and screens code for possible local paths, credentials, network access, shell calls and installations. It never executes package code. Import checks cover simple Python and R statements. Inspect every dependency manually, including dynamically generated paths and other languages. Review the contents, data rights, metadata and applicable deposit requirements under the [package procedure](package.md). A renamed restricted file or indirect network call can escape these checks.

Use the `sha256` map for the manually inspected files. Match each path, role and digest to the export handoff. Run the checker again on the final replication folder and compare its inventory with the approved list. Copying the folder by hand after export invalidates the receipt if the contents change.

Investigate each finding. Fix defects on a copy and log the changes. Document harmless matches with evidence. Preserve previous reports and rerun the check after changes. Never remove a necessary input to silence a warning.

## 3. Compare two clean runs

Under the [access and isolation rules](PROTOCOL.md), use two fresh extractions of the same bundle in separate sessions. Run the documented command with the approved inputs and recorded environment, seeds and settings. Keep external files in their authorized environment. Confirm each expected output was absent at the start, each command succeeded and the outputs are newly generated. Save logs outside the output folders. Keep the staged package, FIRST and SECOND in three separate locations.

```
python -B scripts/check_package.py MANIFEST.json PACKAGE --runs FIRST SECOND
```

For a deterministic file, add `expected_sha256` to its output entry before the two runs. Use the lowercase SHA-256 of the independently verified audit output. Both runs must match it. For a file with numerical tolerances, compare the estimates with the audit separately.

Use the two output folders as FIRST and SECOND. Verify that the manifest and package hashes still match the preflight and each extraction. The comparator cannot establish run independence, access permissions or that the supplied outputs came from the command. Compare the resulting numbers independently with the audit and published exhibits.

For a notebook, `manual_dependency_check` can keep the checker at `review` (exit 1) even after someone has inspected the file and both runs agree. Retain that result and the signed manual check together. Resolve any other flags separately.

| Status | Exit | Meaning |
|---|---:|---|
| `preflight` | 0 | Static checks completed. Execution remains untested. |
| `runs_agree` | 0 | The two supplied output sets agree under the declared criteria. |
| `review` | 1 | Review the flagged items and record their disposition. |
| `blocked` | 2 | Resolve invalid inputs, absent files, mismatches or unsafe file structures before claiming a clean test. |

Invalid manifests and unsafe paths can stop the scan before the inventory is complete. Record which steps ran and any limits in the handoff. Preserve discrepancies for follow-up, including visual changes that numerical comparisons miss.

After changing these checks, run `python -B scripts/test_package.py` on the included fictional cases.

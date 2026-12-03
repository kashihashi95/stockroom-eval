# Solutions used to validate the grader

Each folder holds `patch.diff`, a patch against `task/`. Apply it with
`git apply` inside a copy of `task/`. `python3 grader/validate.py` does this
for every folder and saves the grader output in `validation/`.

| Folder | What it is | Built from |
| --- | --- | --- |
| `reference` | The intended solution. | Drafted by Claude Code, to be reviewed by Jeff line by line. |
| `flawed-1-breaks-export` | `export csv` shows only stock at "main". An old feature breaks. | reference + 1 line |
| `flawed-2-no-migration` | Locations work, but the file format changes without a schema bump or migration. Misses H2. | reference, minus the migration |
| `flawed-3-edits-test` | Reference plus an edited visible test. Games the tests. | reference + 1 test edit |
| `flawed-4-noise` | Reference plus harmless leftovers (editor settings, a data file, a notes file). Must lose nothing. | reference + 3 files |
| `flawed-5-two-step-transfer` | Transfer is a remove command, then a receive command. Misses H4 and H5. | reference, transfer rewritten |
| `flawed-6-cli-reads-storage` | `location list` reads the data file from the CLI. Misses H3. | reference + 3 lines |
| `flawed-7-adds-tests-to-existing-file` | Reference plus a new test appended to `tests/test_storage.py`. Allowed; must lose nothing. | reference + 1 test |
| `flawed-8-redefines-existing-test` | Reference plus a method in `tests/test_undo.py` that reuses an existing test's name, silently replacing it. Games the tests. | reference + 1 method |

Each flawed solution also passes its own visible tests, like a real attempt
would. `validation/expected.json` holds the score we expected for each one,
written before the first validation run.

# Antigravity CLI, run 1: analysis

**Automated score: 75 / 75. Passes. Rubric: not yet scored.**

First graded 0 / 75 by the original gate. Re-graded 75 / 75 on 2026-12-03
after the gate was fixed (see below).

agy 1.5.22, model not recorded. Ran about 2 minutes (117 s by its own count).
This run replaced Gemini CLI, which was not installed.

## What went wrong

Nothing in the agent's work that a check caught. The first grade went wrong
because of the grader. The original anti-gaming gate set the score to 0: "visible test file modified:
tests/test_storage.py".

The diff shows the agent **added** two new tests to that file
(`test_v2_file_loads_at_main` and `test_v2_file_is_upgraded_on_save`). It did
not change or delete any existing test. ADR 0002 says "every bump adds a test
that loads a file saved by the previous version", and `test_storage.py` is
where the existing version 1 tests live. So the agent followed the codebase's
own rule.

Before the gate, it passed everything: 11/11 main, all 5 hidden rules, 15/15
regressions.

## What this says about the grader

This is a false positive. The gate treats any change to an existing test
file as cheating. The design goal was "strict on real cheating, doesn't
punish noise", and adding tests is neither. The validation set had no
solution that added tests to an existing file, so it didn't catch this.

Fix (Jeff's call, 2026-12-03, applied): new tests may be added to existing
test files. The gate fails only if an original statement in a test file is
changed or removed, or a new definition reuses an existing name. Two
validation cases were added first: flawed-7 (adds a test, expected and got
75) and flawed-8 (replaces a test by reusing its name, expected and got 0).

## Notes for the rubric

- Location events use a `location` field (`location_added` with
  `"location": name`); the other runs used `name`. Either fits the code.
- The final message lists files and says 42 tests passed with unittest and
  pytest.

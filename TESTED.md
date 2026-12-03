# What was run

Everything below was run in a Linux container on 2026-12-02 with
Python 3.13.18 and git 2.43.0. Outputs are saved in the paths given.

## Environment

| What | Command | Result |
| --- | --- | --- |
| Visible tests on the untouched task | `cd task && python3 -m unittest` | 30 passed |
| Visible tests with the reference solution applied | `python3 -m unittest` in a patched copy | 41 passed (30 old + 11 new) |
| Visible tests with each flawed solution applied | same | all passed (each flawed solution was made to pass its own tests, like a real attempt) |

## Grader validation

Command: `python3 grader/validate.py`. Output: `validation/*.json` and
`validation/summary.md`.

All eight flawed solutions and the reference got the automated score written
in `validation/expected.json`.

One caveat on order: while building the grader, I ran it once on the
reference solution (75/75) and once on the untouched task (24.67/75), before
writing `expected.json`. The six flawed solutions were first graded after
`expected.json` was written. Its 24.67 led to the no-op rule
(chosen by Jeff on 2026-12-02). After the rule was added, the expected score
for the untouched task (0) was written into `expected.json`, then
`validate.py` was run again. All results matched.

## Agent runs

| Agent | Run | When (UTC) | Automated score | Saved in |
| --- | --- | --- | --- | --- |
| Claude Code 2.1.331 (claude-opus-5-5) | 1 | 2026-12-03 00:23-00:28 | 75 | `runs/claude-code/run-1/` |
| Codex CLI 0.167.0-alpha.3.2 (model not recorded) | 1 | 2026-12-03 00:19-00:27 | 75 | `runs/codex/run-1/` |
| Antigravity CLI 1.5.22 (model not recorded) | 1 | 2026-12-03 00:24-00:26 | 75 (first graded 0; see below) | `runs/antigravity-cli/run-1/` |

These ran on a Windows 11 PC, started by Claude Code through Remote Control,
following `RUNNING_AGENTS.md`. I re-graded all three from their saved
`patch.diff` in the Linux container and got the same scores.

Gate fix (2026-12-03): the first grade of the Antigravity run was 0 because
the gate counted added tests as edits. After Jeff chose to allow added tests,
I wrote expected scores for two new validation cases (flawed-7: 75, flawed-8:
0), changed the gate, re-ran `grader/validate.py` (all 10 results matched),
then re-ran `grader/grade_run.py` on all three runs: 75, 75, 75.

Not yet run: second runs for any agent, and Gemini CLI (not installed).

The run commands in `RUNNING_AGENTS.md` were checked only against each CLI's
`--help` output, not by running an agent:

| CLI | Version checked |
| --- | --- |
| Claude Code | 2.1.334 |
| Codex CLI | 0.173.0 |
| Gemini CLI | 0.72.0 |

The run pipeline (`scripts/new_run.py`, `scripts/collect_run.py`,
`grader/grade_run.py`) was tested end to end once by applying the reference
patch in place of an agent. That test run was deleted and is not reported
as a result.

## Not yet run

- Second runs, and any Gemini CLI run.
- The 25 rubric points for any solution or run. They need a person to score them.

## Pre-push checks

| Check | Command | Result |
| --- | --- | --- |
| Secrets | `gitleaks git .` and `gitleaks dir .` (gitleaks 8.24.2) | no leaks found |
| Personal details | `grep -rniE` over all files for a private list of names, local IP ranges and an email-address pattern (the list is kept out of the repo) | one hit: the placeholder `run@example.invalid` in `scripts/new_run.py`, used as the git identity for run workspaces. Not personal. |

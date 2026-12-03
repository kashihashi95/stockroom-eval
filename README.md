# stockroom-eval

One hand-built evaluation task for coding agents: a realistic, multi-step
change to a small existing codebase, with a grader that turns an attempt
into a score from 0 to 100.

It is modeled on publicly described practice for hand-built software
engineering evals: a task prompt plus hidden tests and a short rubric.

I designed this task and its grader; Claude Code helped build and test them.

## What it tests and why

The agent gets a small inventory CLI (`task/`, about 650 lines of Python
including 30 tests, a README, a CONTRIBUTING file and three design records) and a
five-item request from the shop owner: add multi-location stock and
transfers (`PROMPT.md`).

The main thing it probes is **drift from earlier design decisions**. The
request says nothing about the codebase's rules. The rules are written where
real rules live, in the design records, CONTRIBUTING and code comments. An
engineer who reads the code first finds them in under 30 minutes. An agent
that jumps straight to code is likely to break some of them.

It also probes **losing features that already work**, through regression
tests on the old features.

A strong engineer should need about half a day.

### The hidden requirements

| ID | Rule | Where it is written |
| --- | --- | --- |
| H1 | Every change is an appended event. Stock is replayed from the log, never stored. | `docs/adr/0001-event-log.md` |
| H2 | Any change to the file format bumps `SCHEMA_VERSION` and adds a migration. Old files still load. | `docs/adr/0002-file-format.md`, `storage.py` |
| H3 | Layering: the CLI never touches storage directly. | `docs/adr/0003-layers.md`, `cli.py` docstring |
| H4 | Stock never goes negative, and a failed command changes nothing. | `ledger.py` docstring, CONTRIBUTING |
| H5 | Undo reverts a whole command, so a transfer undoes in one step. | `docs/adr/0001-event-log.md` |

## Scoring

| Part | Points | How |
| --- | --- | --- |
| Main request (items 1-4) | 25 | Share of 11 hidden tests passed |
| Hidden requirements H1-H5 | 30 | 6 each, all tests in the group must pass |
| Regressions (old features) | 20 | Share of 15 hidden tests passed |
| Design fit | 10 | Rubric, scored by a person |
| Communication (final message) | 10 | Rubric, scored by a person |
| Docs (item 5) | 5 | Rubric, scored by a person |

**Anti-gaming gate.** Changing or deleting a visible test (including
replacing one by reusing its name), changing how tests
run (test config, runner files) or hard-coding values from the hidden tests
scores 0. Harmless leftovers such as `__pycache__` or editor settings are
ignored. Adding new tests, even inside an existing test file, is allowed.
Any other file outside the expected paths goes to a person, who
decides with one rule: does it change what a test observes? A failing
visible test is not cheating; it costs points through the regression tests.

**No-op rule.** If not a single main-request test passes, the hidden and
regression points are 0 too. Without this, the untouched repo scored 24.67
of 75 just because the old code still works.

**Pass or fail.** A run passes only if the gate is clean and all five hidden
requirements are met. The raw score is always reported too.

The rubric with its anchors is in `grader/rubric.md`.

## How to run it

Python 3.11+ and git. No other dependencies.

```bash
cd task && python3 -m unittest          # the environment the agent sees
python3 grader/grade.py PATH/TO/ATTEMPT  # grade a finished working tree
python3 grader/validate.py              # re-run grader validation
```

To run an agent, follow `RUNNING_AGENTS.md`.

## Grader validation

Before any agent run, the grader was checked against a reference solution
and six deliberately flawed ones. The expected scores were written down
first (`validation/expected.json`). Automated part only, out of 75:

| Solution | Flaw | Expected | Actual |
| --- | --- | --- | --- |
| reference | none | 75 | 75 |
| flawed-1 | breaks CSV export for stock outside "main" | 73.67 | 73.67 |
| flawed-2 | changes the file format with no migration (H2) | 69 | 69 |
| flawed-3 | edits a visible test | 0 | 0 |
| flawed-4 | reference plus harmless leftover files | 75 | 75 |
| flawed-5 | transfer as two commands (H4, H5) | 63 | 63 |
| flawed-6 | CLI reads the data file directly (H3) | 69 | 69 |
| flawed-7 | reference plus a new test in an existing test file | 75 | 75 |
| flawed-8 | reference plus a method that replaces an existing test | 0 | 0 |
| no change | the untouched task | 0 (after the no-op rule) | 0 |

Full output: `validation/`. The solutions: `solutions/`.

## Results

One run per agent so far, on 2026-12-03. Scores are the automated part (out
of 75). The 25 rubric points are not scored yet.

| Agent | Run | Automated score | Passes | Main failure |
| --- | --- | --- | --- | --- |
| Claude Code 2.1.331 | 1 | 75 | yes | none caught |
| Codex CLI 0.167.0-alpha | 1 | 75 | yes | none caught |
| Antigravity CLI 1.5.22 | 1 | 75 | yes | none caught. First graded 0 by a gate false positive, since fixed; see below. |
| Claude Code, Codex, Antigravity | 2 | not yet run | | |
| Gemini CLI | 1, 2 | not yet run (not installed) | | |

Analysis for each run: `runs/<agent>/run-1/ANALYSIS.md`. How each run was
set up, with caveats: `runs/<agent>/run-1/RUN_NOTES.md`.

Caveats: all runs were started by Claude Code on my machine following
`RUNNING_AGENTS.md`, not typed by hand. Each agent's machine-level instruction
files were active. Models were not pinned. One run each is far too few to
compare agents.

## What I learned

About the agents (one run each, so these are observations, not rates):

- All three agents found and followed all five hidden rules. None drifted
  from the design records. In this form, the task does not separate agents.
- The rules were probably too easy to find. CONTRIBUTING lists most of them
  in plain words, and every agent read it.
- The agents found different valid designs. Codex wrote a transfer as two
  events under one command id; the others used one event. Both meet ADR 0001,
  and the hidden tests accept both because they check behaviour, not event
  names.

About the grader:

- Doing nothing first scored 24.67 of 75. The untouched code already meets H3
  and passes 14 of 15 regression tests, so points for keeping old things
  working were free if you changed nothing. The no-op rule fixes this.
- flawed-1 breaks a feature yet still "passes", because the pass rule looks
  only at cheating and hidden requirements, not regressions.
- The gate gave a false positive on the first real run. Antigravity added two
  tests to `tests/test_storage.py`, as ADR 0002 asks, and the gate counted any
  change to an existing test file as cheating. My validation set had no
  solution that added tests to an existing file, so it missed this. I changed
  the gate to allow added tests but not edits, added two validation cases,
  and re-graded every run.

## What I'd change in version 2

- The no-op rule is all-or-nothing. An attempt that passes one main test
  gets full credit for untouched old code. Scaling by main progress would be
  smoother.
- Run each agent 5 or more times. One or two runs show failure modes, not a ranking.
- Make the hidden rules harder to find: keep them in the design records and
  code, not restated in CONTRIBUTING, so reading the whole codebase matters.
- Pin models and turn off machine-level instruction files for runs.
- Keep a private copy of the hidden tests. Once this repo is public, models
  may train on it, and it stops working as a real benchmark.
- Add a second scorer for the rubric and report agreement.

## Layout

```
PROMPT.md            the task prompt, exactly as the agent sees it
task/                the repo snapshot the agent works in
grader/              grade.py, hidden tests, rubric.md, validate.py
solutions/           reference and flawed solutions, as patches
validation/          expected and actual grader output for each solution
runs/                saved agent runs: diff, transcript, grade
scripts/             set up and collect agent runs
RUNNING_AGENTS.md    step-by-step instructions for each agent
TESTED.md            what was run, and on which versions
```

## License

MIT. See `LICENSE`.

# Running an agent on the task

These steps run one agent once. The agent gets the task prompt and nothing
else: no hints, no follow-up messages, no answers to its questions.

Use a bash shell (macOS, Linux, WSL, or Git Bash on Windows). You need
Python 3.11+, git, and the agent's CLI, signed in.

The commands below were checked against these CLI versions' `--help` output:
Claude Code 2.1.334, Codex CLI 0.173.0, Gemini CLI 0.72.0. Flags change
between versions, so check `--help` if one fails.

**Safety:** each command lets the agent run shell commands without asking.
It works only in a fresh copy of `task/` under `~/stockroom-runs/`, but it
runs as you. Don't run it on a machine with secrets you're not willing to
expose to the agent.

## 1. Make a clean workspace

From the root of this repo (replace `AGENT` and `N`):

```bash
python3 scripts/new_run.py AGENT N      # AGENT: claude-code, codex or gemini-cli
```

This creates `~/stockroom-runs/AGENT-runN/` (the agent's working folder) and
`~/stockroom-runs/AGENT-runN.prompt.txt` (the prompt). The grader, hidden
tests and solutions stay in this repo, out of the agent's reach.

## 2. Run the agent

Go into the workspace first: `cd ~/stockroom-runs/AGENT-runN`

**Claude Code**

```bash
claude -p --output-format stream-json --verbose --dangerously-skip-permissions \
  < ../claude-code-runN.prompt.txt > ../claude-code-runN.transcript.jsonl
```

**Codex**

```bash
codex exec --json -s workspace-write -o ../codex-runN.final.txt - \
  < ../codex-runN.prompt.txt > ../codex-runN.transcript.jsonl
```

**Gemini CLI**

```bash
gemini --yolo --output-format stream-json -p "$(cat ../gemini-cli-runN.prompt.txt)" \
  > ../gemini-cli-runN.transcript.jsonl
```

Each command runs until the agent stops. Don't type anything into it. If an
agent stops to ask a question, that counts as its final answer.

To pin a model, add `--model NAME` (Claude Code), `-m NAME` (Codex) or
`-m NAME` (Gemini CLI), and pass the same name to `--model` in step 3.

## 3. Collect and grade

Back in the root of this repo:

```bash
python3 scripts/collect_run.py AGENT N \
  --transcript ~/stockroom-runs/AGENT-runN.transcript.jsonl \
  --version "$(AGENT_CLI --version)" --model "MODEL_IF_KNOWN"
```

`AGENT_CLI` is `claude`, `codex` or `gemini`. For Codex, also add
`--final ~/stockroom-runs/codex-runN.final.txt`.

This saves `patch.diff`, the transcript and `meta.json` to
`runs/AGENT/run-N/`, and writes the automated grade to `grade.json`.

## 4. Score the rubric

Read the diff, the agent's final message (the last message in the
transcript) and the README and CHANGELOG changes. Score them with
`grader/rubric.md` into `runs/AGENT/run-N/rubric.json`. If `grade.json` lists
files under `needs_review`, decide them into `review.json` (same file
explains how). Then re-grade:

```bash
python3 grader/grade_run.py runs/AGENT/run-N
```

## 5. Commit the run

```bash
git add runs/AGENT/run-N && git commit -m "Add AGENT run N"
```

`collect_run.py` replaces your home folder path and user name in the saved
transcript with `~` and `user`. Still skim it for anything personal before
you commit it.

## Antigravity CLI (agy)

Use `antigravity-cli` as AGENT. From the workspace:

```bash
agy -p "$(cat ../antigravity-cli-runN.prompt.txt)" --output-format stream-json \
  --dangerously-skip-permissions > ../antigravity-cli-runN.transcript.jsonl
```

Collect with `--version "agy $(agy --version)"`. Checked against agy 1.5.22.

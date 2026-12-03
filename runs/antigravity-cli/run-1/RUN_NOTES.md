# antigravity-cli run 1: how it was run

- Launched by Claude Code via Remote Control on Jeff's own Windows 11 PC, following RUNNING_AGENTS.md (Git Bash; `python` used for `python3`, which is a Store stub on this PC).
- Started 2026-12-03T00:24:17Z, ended 2026-12-03T00:26:18Z (UTC).
- Model: not pinned. The transcript doesn't name it.
- Ran with the Claude Code host session's CLAUDE*/ANTHROPIC* environment variables removed, so the agent used its own normal sign-in.
- Machine-level instruction files were in effect, because RUNNING_AGENTS.md's command doesn't turn them off: Antigravity's own user settings. This is the Antigravity CLI (`agy` 1.5.22), run in place of Gemini CLI, which isn't installed. Command: `agy -p "$(cat ../antigravity-cli-run1.prompt.txt)" --output-format stream-json --dangerously-skip-permissions > ../antigravity-cli-run1.transcript.jsonl`.
- Rubric (step 4): not yet scored. grade.json holds the automated score only.

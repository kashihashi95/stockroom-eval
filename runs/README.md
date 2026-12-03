# Runs

Automated scores (grade.json), out of 75. Rubric not yet scored for any run.

| Agent | Run | Automated | Notes |
|---|---|---|---|
| Claude Code 2.1.331 | 1 | 75 / 75 | gate ok |
| Codex CLI 0.167.0-alpha.3.2 | 1 | 75 / 75 | gate ok |
| Antigravity CLI (agy) 1.5.22 | 1 | 75 / 75 | gate ok after the 2026-12-03 gate fix. First graded 0: the old gate counted its two added tests in tests/test_storage.py as cheating |
| Gemini CLI | - | not yet run | not installed on the PC |

All runs were launched by Claude Code via Remote Control on Jeff's machine on 2026-12-03. See each run's RUN_NOTES.md.

Failure analysis for each run: `runs/<agent>/run-1/ANALYSIS.md`.

Transcripts were scrubbed after collection: the machine-setup lists in the
init events (MCP servers, skills, plugins) were removed, and a user name
that the streaming output had split across events was replaced with `user`.

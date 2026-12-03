# codex run 1: how it was run

- Launched by Claude Code via Remote Control on Jeff's own Windows 11 PC, following RUNNING_AGENTS.md (Git Bash; `python` used for `python3`, which is a Store stub on this PC).
- Started 2026-12-03T00:19:47Z, ended 2026-12-03T00:27:28Z (UTC).
- Model: not pinned. The transcript doesn't name it; ~/.codex/config.toml's default is gpt-6-astra, not confirmed.
- Ran with the Claude Code host session's CLAUDE*/ANTHROPIC* environment variables removed, so the agent used its own normal sign-in.
- Machine-level instruction files were in effect, because RUNNING_AGENTS.md's command doesn't turn them off: ~/.codex/AGENTS.md (Jeff's Codex working policy). The Codex CLI used is the one bundled with the Codex desktop app (codex-cli 0.167.0-alpha.3.2), since no standalone codex is on PATH. Codex's configured MCP servers failed to connect during the run (stderr), which didn't block it.
- Rubric (step 4): not yet scored. grade.json holds the automated score only.

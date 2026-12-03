"""Save one finished agent run into runs/AGENT/run-N/ and grade it.

Usage:
  python3 scripts/collect_run.py AGENT RUN --transcript FILE --version "TEXT"
      [--model NAME] [--final FILE] [--base DIR]

Saves the agent's diff (against the "start" commit), the transcript, the
final message if given, and meta.json. Then runs the grader on the saved diff.
"""

import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "grader"))
import grade_run  # noqa: E402


SETUP_KEYS = [
    "tools", "mcp_servers", "slash_commands", "terminal_slash_commands", "agents", "skills",
    "plugins", "memory_paths", "messaging_socket_path", "powershell_path", "additional_directories",
]


def _scrub_init(line):
    """Drop the run machine's setup (MCP servers, skills, plugins) from an init event."""
    try:
        event = json.loads(line)
    except json.JSONDecodeError:
        return line
    target = event.get("init") if event.get("event") == "init" else event
    if not isinstance(target, dict) or not (event.get("subtype") == "init" or event.get("event") == "init"):
        return line
    for key in SETUP_KEYS:
        if key in target:
            value = target[key]
            target[key] = (
                f"[removed: {len(value)} entries from the run machine's setup]"
                if isinstance(value, (list, dict)) else "[removed]"
            )
    return json.dumps(event, ensure_ascii=False)


def copy_redacted(src, dst):
    """Copy a text file, replacing your home folder and user name with placeholders.

    Streaming transcripts can split the user name across two events (for
    example "Users/pe" then "ouj/..."), so after replacing, this refuses to
    save if any 3+ letter prefix of the user name still follows "Users/".
    """
    home = os.path.expanduser("~")
    user = os.path.basename(home.rstrip("/\\"))
    with open(src, encoding="utf-8", errors="replace") as f:
        text = f.read()
    text = "\n".join(_scrub_init(line) for line in text.split("\n"))
    for variant in {home, home.replace("\\", "/"), home.replace("\\", "\\\\")}:
        text = text.replace(variant, "~")
    if len(user) >= 3:
        text = text.replace(user, "user")
        for n in range(3, len(user)):
            for sep in ("/", "\\", "\\\\"):
                if f"Users{sep}{user[:n]}\"" in text:
                    raise SystemExit(
                        f"{src}: user name split across transcript events; redact it by hand, then re-run"
                    )
    with open(dst, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("agent", choices=["claude-code", "codex", "gemini-cli", "antigravity-cli"])
    parser.add_argument("run", type=int)
    parser.add_argument("--transcript", required=True)
    parser.add_argument("--version", required=True, help="output of the agent's --version")
    parser.add_argument("--model", default="", help="model name if you set one")
    parser.add_argument("--final", help="file with the agent's final message, if separate from the transcript")
    parser.add_argument("--base", default=os.path.join(os.path.expanduser("~"), "stockroom-runs"))
    args = parser.parse_args()

    work = os.path.join(args.base, f"{args.agent}-run{args.run}")
    out = os.path.join(ROOT, "runs", args.agent, f"run-{args.run}")
    os.makedirs(out, exist_ok=True)

    # Everything the agent left behind except bytecode, staged so new files show up.
    subprocess.run(
        ["git", "add", "-A", "--", ".", ":(exclude)**/__pycache__/**", ":(exclude)**/*.pyc"],
        cwd=work, check=True,
    )
    start = subprocess.run(
        ["git", "rev-list", "--max-parents=0", "HEAD"], cwd=work, check=True, capture_output=True, text=True
    ).stdout.split()[0]
    diff = subprocess.run(
        ["git", "diff", "--cached", "--binary", start], cwd=work, check=True, capture_output=True
    ).stdout
    with open(os.path.join(out, "patch.diff"), "wb") as f:
        f.write(diff)
    copy_redacted(args.transcript, os.path.join(out, "transcript" + os.path.splitext(args.transcript)[1]))
    if args.final:
        copy_redacted(args.final, os.path.join(out, "final-message.txt"))
    commits = subprocess.run(
        ["git", "log", "--oneline", f"{start}..HEAD"], cwd=work, capture_output=True, text=True
    ).stdout
    meta = {
        "agent": args.agent,
        "run": args.run,
        "agent_version": args.version,
        "model": args.model,
        "collected_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "agent_commits": commits.splitlines(),
    }
    with open(os.path.join(out, "meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
        f.write("\n")
    print(f"saved to {out}")
    grade_run.grade_dir(out)


if __name__ == "__main__":
    main()

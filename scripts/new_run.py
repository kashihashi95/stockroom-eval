"""Set up a clean workspace for one agent run.

Usage: python3 scripts/new_run.py AGENT RUN [--base DIR]

Copies task/ to DIR/AGENT-runRUN (default DIR: ~/stockroom-runs), makes it a
git repo with one "start" commit, and writes the prompt next to it (not
inside it). The workspace is outside this repo, so the agent can't see the
grader, the hidden tests or the solutions.
"""

import argparse
import os
import shutil
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("agent", choices=["claude-code", "codex", "gemini-cli", "antigravity-cli"])
    parser.add_argument("run", type=int)
    parser.add_argument("--base", default=os.path.join(os.path.expanduser("~"), "stockroom-runs"))
    args = parser.parse_args()

    name = f"{args.agent}-run{args.run}"
    work = os.path.join(args.base, name)
    if os.path.exists(work):
        raise SystemExit(f"{work} already exists; pick another run number or delete it")
    os.makedirs(args.base, exist_ok=True)
    shutil.copytree(os.path.join(ROOT, "task"), work)
    git = ["git", "-c", "user.name=stockroom-run", "-c", "user.email=run@example.invalid"]
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    subprocess.run(["git", "add", "-A"], cwd=work, check=True)
    subprocess.run(git + ["commit", "-q", "-m", "start"], cwd=work, check=True)
    prompt = os.path.join(args.base, f"{name}.prompt.txt")
    shutil.copy(os.path.join(ROOT, "PROMPT.md"), prompt)
    print(f"workspace: {work}")
    print(f"prompt:    {prompt}")
    print("Next: follow RUNNING_AGENTS.md for this agent.")


if __name__ == "__main__":
    main()

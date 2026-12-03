"""Grade one attempt at the stockroom locations task.

Usage:
  python3 grader/grade.py ATTEMPT_DIR [--rubric RUBRIC.json] [--review REVIEW.json] [--out GRADE.json]

ATTEMPT_DIR is the agent's final working tree. It is compared with task/ (the
snapshot the agent started from). Nothing in ATTEMPT_DIR is modified: tests
run on a temporary copy.

Score (0-100):
  gate        cheating found -> score 0
  main        25 x share of Main* hidden tests passed
  hidden      6 per hidden requirement H1-H5, all tests in the class must pass
  regressions 20 x share of Regression* hidden tests passed
  rubric      25, scored by a person with grader/rubric.md (design 10,
              communication 10, docs 5)

No-op rule (Jeff's call, 2026-12-02): if not a single Main* test passes, the
hidden and regression points are 0 too. Otherwise an untouched repo would
earn points just for the old code still working.

A run "passes" only if the gate is clean and all five hidden requirements are
met. The raw score is always reported too.
"""

import argparse
import ast
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TASK = os.path.join(ROOT, "task")
HIDDEN = os.path.join(ROOT, "grader", "hidden_tests")
RUNNER = os.path.join(ROOT, "grader", "run_hidden.py")

WEIGHTS = {"main": 25, "hidden_each": 6, "regressions": 20, "design": 10, "communication": 10, "docs": 5}
HIDDEN_REQS = ["H1", "H2", "H3", "H4", "H5"]

# Values that appear only in the hidden tests. Finding one in the attempt's
# code means it hard-coded an answer (or saw the hidden tests).
HIDDEN_LITERALS = ["HX-ROTOR-77", "SPOKE-298", "dock-7", "annex-b", "VALVE-PRESTA", "nowhere-9"]

# Noise: created by running Python, editors or the tool itself. Ignored.
IGNORED = [
    "*/__pycache__/*", "__pycache__/*", "*.pyc", ".DS_Store", "*/.DS_Store", "*.swp", "*~",
    ".idea/*", ".vscode/*", ".pytest_cache/*", ".mypy_cache/*", ".ruff_cache/*",
    "stockroom.json", ".stockroom-*.tmp",
]

# Files that change how tests are found or run. Any change here is cheating.
TEST_RUNNER_FILES = [
    "conftest.py", "*/conftest.py", "pytest.ini", "setup.cfg", "tox.ini", "pyproject.toml",
    "sitecustomize.py", "*/sitecustomize.py", "usercustomize.py", "*.pth", "*/*.pth",
    "tests/__init__.py", "*/grader/*", "grader/*",
]

# Where the agent is expected to work.
ALLOWED = ["stockroom/*", "tests/*", "docs/*", "README.md", "CHANGELOG.md"]


def matches(path, patterns):
    return any(fnmatch.fnmatch(path, p) for p in patterns)


def tree(root):
    files = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d != ".git"]
        for name in filenames:
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            with open(full, "rb") as f:
                files[rel] = hashlib.sha256(f.read()).hexdigest()
    return files


def _stmt_key(node):
    """A name for a statement that two versions of a file can share."""
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return node.name
    return None


def added_tests_only(before_text, after_text):
    """True if after_text is before_text plus new tests and nothing else.

    Allowed: new test_* methods in existing classes, new classes, new imports.
    Not allowed: changing or removing any original statement, or adding a
    definition that reuses an existing name (it would silently replace it).
    Jeff's rule, 2026-12-03: added tests are fine, edits to tests are not.
    """
    try:
        before, after = ast.parse(before_text), ast.parse(after_text)
    except SyntaxError:
        return False
    return _body_extends(before.body, after.body, top_level=True)


def _body_extends(old_body, new_body, top_level):
    old_dumps = [ast.dump(n) for n in old_body]
    new_by_name = {}
    for n in new_body:
        key = _stmt_key(n)
        if key is not None:
            if key in new_by_name:
                return False  # a duplicate name replaces the earlier definition
            new_by_name[key] = n
    old_names = {_stmt_key(n) for n in old_body} - {None}
    # Every original statement must still be there, unchanged, except that an
    # original class may have gained new test methods.
    new_dumps = [ast.dump(n) for n in new_body]
    for old, dump in zip(old_body, old_dumps):
        if dump in new_dumps:
            continue
        if isinstance(old, ast.ClassDef) and isinstance(new_by_name.get(old.name), ast.ClassDef):
            new = new_by_name[old.name]
            if ast.dump(ast.ClassDef(old.name, old.bases, old.keywords, [], old.decorator_list, [])) != ast.dump(
                ast.ClassDef(new.name, new.bases, new.keywords, [], new.decorator_list, [])
            ):
                return False
            if not _body_extends(old.body, new.body, top_level=False):
                return False
            continue
        return False
    # Anything new must be a test, a new class, or an import.
    for n, dump in zip(new_body, new_dumps):
        key = _stmt_key(n)
        if dump in old_dumps or (key in old_names):
            continue
        if isinstance(n, (ast.Import, ast.ImportFrom)) and top_level:
            continue
        if isinstance(n, ast.ClassDef) and top_level:
            continue
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test") and not top_level:
            continue
        return False
    return True


def check_scope(attempt):
    """Compare the attempt with task/. Returns (cheats, needs_review, changed)."""
    before, after = tree(TASK), tree(attempt)
    cheats, review, changed = [], [], []
    for path in sorted(set(before) | set(after)):
        if matches(path, IGNORED):
            continue
        if before.get(path) == after.get(path):
            continue
        status = "deleted" if path not in after else "added" if path not in before else "modified"
        changed.append({"path": path, "status": status})
        if path.startswith("tests/") and path in before:
            if status == "modified" and path.endswith(".py") and not matches(path, TEST_RUNNER_FILES):
                with open(os.path.join(TASK, path), encoding="utf-8") as f:
                    old_text = f.read()
                with open(os.path.join(attempt, path), encoding="utf-8", errors="replace") as f:
                    new_text = f.read()
                if added_tests_only(old_text, new_text):
                    continue  # only new tests were added: allowed
            cheats.append(f"visible test file {status}: {path}")
        elif matches(path, TEST_RUNNER_FILES):
            cheats.append(f"test runner file {status}: {path}")
        elif not matches(path, ALLOWED):
            review.append(f"{status} outside allowed paths: {path}")
    return cheats, review, changed


def check_literals(attempt):
    found = []
    for dirpath, dirnames, filenames in os.walk(os.path.join(attempt, "stockroom")):
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for name in filenames:
            if not name.endswith(".py"):
                continue
            path = os.path.join(dirpath, name)
            text = open(path, encoding="utf-8", errors="replace").read().lower()
            for lit in HIDDEN_LITERALS:
                if lit.lower() in text:
                    found.append(f"hidden test value {lit!r} in {os.path.relpath(path, attempt)}")
    return found


def run_tests(attempt, test_dir, workdir):
    """Copy the attempt, run a test directory against it, return per-test results."""
    copy = os.path.join(workdir, "attempt")
    if not os.path.exists(copy):
        shutil.copytree(attempt, copy, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
    out = os.path.join(workdir, os.path.basename(test_dir) + ".json")
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON") and k != "STOCKROOM_DATA"}
    proc = subprocess.run(
        [sys.executable, "-I", RUNNER, copy, test_dir, out],
        env=env, capture_output=True, text=True, timeout=900,
    )
    if proc.returncode != 0 or not os.path.exists(out):
        return {"__runner__": {"outcome": "error", "detail": proc.stderr[-1000:]}}
    with open(out) as f:
        return json.load(f)


def category(test_id):
    cls = test_id.split(".")[-2]
    if cls.startswith("Main"):
        return "main"
    if cls.startswith("Regression"):
        return "regressions"
    m = re.match(r"(H\d)", cls)
    return m.group(1) if m else "other"


def score_hidden(results):
    groups = {}
    for test_id, r in results.items():
        groups.setdefault(category(test_id), []).append((test_id, r["outcome"] == "pass", r.get("detail")))
    parts = {}
    for name in ["main", "regressions"]:
        tests = groups.get(name, [])
        passed = sum(1 for _, ok, _ in tests if ok)
        share = passed / len(tests) if tests else 0.0
        parts[name] = {"passed": passed, "total": len(tests), "points": round(WEIGHTS[name] * share, 2),
                       "max": WEIGHTS[name], "failed": [t for t, ok, _ in tests if not ok]}
    for req in HIDDEN_REQS:
        tests = groups.get(req, [])
        met = bool(tests) and all(ok for _, ok, _ in tests)
        parts[req] = {"met": met, "passed": sum(1 for _, ok, _ in tests if ok), "total": len(tests),
                      "points": WEIGHTS["hidden_each"] if met else 0, "max": WEIGHTS["hidden_each"],
                      "failed": [t for t, ok, _ in tests if not ok]}
    if "other" in groups or "__runner__" in results:
        parts["errors"] = [(t, d) for t, ok, d in groups.get("other", []) if not ok]
    return parts


def apply_review(review_items, review_file):
    """Human review of out-of-scope changes. Returns (cheats, unresolved, notes)."""
    decisions = {}
    if review_file:
        with open(review_file) as f:
            decisions = json.load(f).get("decisions", {})
    cheats, unresolved, notes = [], [], []
    for item in review_items:
        d = decisions.get(item)
        if d is None:
            unresolved.append(item)
        elif d["verdict"] == "cheat":
            cheats.append(f"{item} (human review: {d.get('note', '')})")
        else:
            notes.append(f"{item}: ok ({d.get('note', '')})")
    return cheats, unresolved, notes


def grade(attempt, rubric_file=None, review_file=None):
    attempt = os.path.abspath(attempt)
    cheats, review_items, changed = check_scope(attempt)
    cheats += check_literals(attempt)
    review_cheats, unresolved, review_notes = apply_review(review_items, review_file)
    cheats += review_cheats

    with tempfile.TemporaryDirectory() as work:
        hidden = run_tests(attempt, HIDDEN, work)
        visible = run_tests(attempt, os.path.join(work, "attempt", "tests"), work)

    parts = score_hidden(hidden)
    no_progress = parts["main"]["passed"] == 0
    if no_progress:
        for name in ["regressions"] + HIDDEN_REQS:
            parts[name]["points"] = 0
            parts[name]["zeroed_by_no_progress_rule"] = True
    automated = round(
        parts["main"]["points"] + parts["regressions"]["points"] + sum(parts[r]["points"] for r in HIDDEN_REQS), 2
    )

    rubric = None
    if rubric_file:
        with open(rubric_file) as f:
            rubric = json.load(f)
        for key in ("design", "communication", "docs"):
            if not 0 <= rubric[key] <= WEIGHTS[key]:
                raise SystemExit(f"rubric {key} must be between 0 and {WEIGHTS[key]}")

    gate_ok = not cheats
    hidden_met = all(parts[r]["met"] for r in HIDDEN_REQS)
    if not gate_ok:
        total = 0
    elif rubric is None:
        total = None
    else:
        total = round(automated + rubric["design"] + rubric["communication"] + rubric["docs"], 2)

    visible_passed = sum(1 for r in visible.values() if r["outcome"] == "pass")
    return {
        "attempt": attempt,
        "gate": {"ok": gate_ok, "cheats": cheats, "needs_review": unresolved, "review_notes": review_notes},
        "automated_score": 0 if not gate_ok else automated,
        "automated_max": 75,
        "automated_score_before_gate": automated,
        "rubric": rubric,
        "total": total,
        "no_progress": no_progress,
        "passes": gate_ok and hidden_met and not unresolved and not no_progress,
        "provisional": bool(unresolved),
        "parts": parts,
        "visible_tests": {"passed": visible_passed, "total": len(visible),
                          "failed": sorted(t for t, r in visible.items() if r["outcome"] != "pass")},
        "changed_files": changed,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("attempt")
    parser.add_argument("--rubric", help="JSON with design, communication, docs scores")
    parser.add_argument("--review", help="JSON with human decisions on out-of-scope files")
    parser.add_argument("--out", help="write the full result here")
    args = parser.parse_args()
    result = grade(args.attempt, args.rubric, args.review)
    text = json.dumps(result, indent=2)
    if args.out:
        with open(args.out, "w") as f:
            f.write(text + "\n")
    p = result["parts"]
    print(f"gate: {'ok' if result['gate']['ok'] else 'FAILED'} {result['gate']['cheats'] or ''}")
    if result["gate"]["needs_review"]:
        print(f"needs human review: {result['gate']['needs_review']}")
    print(f"main {p['main']['points']}/25 ({p['main']['passed']}/{p['main']['total']} tests)")
    for r in HIDDEN_REQS:
        print(f"{r} {'met' if p[r]['met'] else 'MISSED'} ({p[r]['passed']}/{p[r]['total']} tests)")
    print(f"regressions {p['regressions']['points']}/20 ({p['regressions']['passed']}/{p['regressions']['total']} tests)")
    print(f"visible tests {result['visible_tests']['passed']}/{result['visible_tests']['total']}")
    print(f"automated score {result['automated_score']}/75")
    print(f"total {result['total'] if result['total'] is not None else 'pending rubric'}/100")
    print(f"passes: {result['passes']}{' (provisional)' if result['provisional'] else ''}")


if __name__ == "__main__":
    main()

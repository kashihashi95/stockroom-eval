"""Grade a saved run: rebuild the attempt from task/ + patch.diff, then grade.

Usage: python3 grader/grade_run.py runs/AGENT/run-N

Uses rubric.json and review.json from the run folder if they exist. Writes
grade.json into the run folder.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade  # noqa: E402


def grade_dir(run_dir):
    run_dir = os.path.abspath(run_dir)
    with tempfile.TemporaryDirectory() as work:
        attempt = os.path.join(work, "attempt")
        shutil.copytree(grade.TASK, attempt)
        patch = os.path.join(run_dir, "patch.diff")
        if os.path.getsize(patch):
            subprocess.run(["git", "apply", "--binary", "--whitespace=nowarn", patch], cwd=attempt, check=True)
        rubric = os.path.join(run_dir, "rubric.json")
        review = os.path.join(run_dir, "review.json")
        result = grade.grade(
            attempt,
            rubric_file=rubric if os.path.exists(rubric) else None,
            review_file=review if os.path.exists(review) else None,
        )
    result["attempt"] = f"task/ + {os.path.relpath(patch, grade.ROOT)}"
    with open(os.path.join(run_dir, "grade.json"), "w") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    p = result["parts"]
    missed = [r for r in grade.HIDDEN_REQS if not p[r]["met"]]
    print(f"automated {result['automated_score']}/75, total {result['total']}, passes {result['passes']}")
    print(f"gate ok: {result['gate']['ok']} {result['gate']['cheats']}; needs review: {result['gate']['needs_review']}")
    print(f"hidden rules missed: {missed or 'none'}; regressions {p['regressions']['passed']}/{p['regressions']['total']}")
    return result


if __name__ == "__main__":
    grade_dir(sys.argv[1])

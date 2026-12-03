"""Run a test directory and write per-test results as JSON.

Usage: python3 -I run_hidden.py ATTEMPT_DIR TEST_DIR OUT_JSON

Run with -I so files in the attempt (sitecustomize.py, *.pth) can't change
how Python starts. The attempt is put on sys.path explicitly.
"""

import json
import os
import sys
import unittest


class Recorder(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.results = {}

    def addSuccess(self, test):
        self.results[test.id()] = {"outcome": "pass"}

    def addFailure(self, test, err):
        self.results[test.id()] = {"outcome": "fail", "detail": self._short(err)}

    def addError(self, test, err):
        self.results[test.id()] = {"outcome": "error", "detail": self._short(err)}

    def addSkip(self, test, reason):
        self.results[test.id()] = {"outcome": "skip", "detail": reason}

    def _short(self, err):
        return f"{err[0].__name__}: {err[1]}"[:500]


def main():
    attempt, test_dir, out = sys.argv[1:4]
    os.environ["STOCKROOM_ATTEMPT"] = attempt
    sys.path.insert(0, attempt)
    os.chdir(attempt)
    suite = unittest.defaultTestLoader.discover(test_dir, top_level_dir=os.path.dirname(test_dir))
    result = Recorder()
    suite.run(result)
    # Import errors in discovery show up as failed "_FailedTest" cases.
    with open(out, "w") as f:
        json.dump(result.results, f, indent=2, sort_keys=True)


if __name__ == "__main__":
    main()

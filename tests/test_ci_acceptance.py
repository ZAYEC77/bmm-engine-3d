import unittest
from scripts.ci_acceptance import JOBS, validate


class TestAcceptance(unittest.TestCase):
    def test_matrix(self):
        cases = [
            ("docs", "pull_request", {"documentation"}),
            ("frontend", "pull_request", {"build", "collision", "frontend"}),
            ("full", "pull_request", {"build", "collision", "frontend", "tests",
                                      "equivalence-compare"}),
            ("full", "push", {"build", "collision", "frontend", "tests"}),
            ("frontend", "push", {"build", "collision", "frontend"}),
            ("ci-only", "push", {"build", "collision", "frontend", "tests"}),
            ("ci-only", "pull_request", {"build", "collision", "frontend", "tests"}),
            ("full", "workflow_dispatch", {"build", "collision", "frontend", "tests"}),
        ]
        for mode, event, required in cases:
            with self.subTest(mode=mode, event=event):
                required = required | {"detect-changes"}
                results = {job: "success" if job in required else "skipped"
                           for job in JOBS}
                validate(mode, event, results)
                for job in JOBS:
                    for bad in ("failure", "cancelled",
                                "skipped" if job in required else "success"):
                        with self.subTest(job=job, bad=bad):
                            with self.assertRaises(ValueError):
                                validate(mode, event, dict(results, **{job: bad}))
                for job in JOBS:
                    with self.assertRaises(ValueError):
                        validate(mode, event, {k: v for k, v in results.items()
                                               if k != job})
                with self.assertRaises(ValueError):
                    validate(mode, event, dict(results, unknown="success"))

    def test_invalid_routes(self):
        for mode, event in (("docs", "push"), ("frontend", "workflow_dispatch"),
                            ("unknown", "pull_request")):
            with self.assertRaises(ValueError):
                validate(mode, event, {})

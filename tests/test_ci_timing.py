import unittest
from scripts.ci_timing import summarize


def job(name, start, end, conclusion="success"):
    return dict(name=name, status="completed", conclusion=conclusion,
                started_at=f"2026-01-01T00:00:{start:02d}Z",
                completed_at=f"2026-01-01T00:00:{end:02d}Z")


class TestTiming(unittest.TestCase):
    def test_parallel_shards_and_dependencies(self):
        result = summarize([
            job("detect-changes", 0, 2), job("build", 3, 13),
            job("collision (0)", 3, 23), job("collision (1)", 3, 18),
            job("frontend", 14, 24), job("assemble", 25, 29),
            job("tests", 0, 0, "skipped"),
        ])
        self.assertEqual(result["job_span_seconds"], 29)
        self.assertEqual(result["runner_seconds"], 61)
        self.assertEqual(result["critical_seconds"], 26)
        self.assertEqual(result["critical_path"][-1], "assemble")

    def test_docs_route(self):
        result = summarize([job("detect-changes", 0, 2),
                            job("documentation", 3, 8),
                            job("assemble", 9, 10)])
        self.assertEqual(result["critical_seconds"], 8)

    def test_reject_unknown_or_unfinished(self):
        for bad in (job("unknown", 0, 1),
                    dict(job("build", 0, 1), status="in_progress")):
            with self.assertRaises(ValueError):
                summarize([bad])

    def test_cancelled_before_start(self):
        cancelled = dict(job("build", 0, 1, "cancelled"),
                         started_at=None, completed_at=None)
        result = summarize([job("detect-changes", 0, 2), cancelled])
        self.assertEqual(result["runner_seconds"], 2)
        self.assertEqual(result["job_span_seconds"], 2)

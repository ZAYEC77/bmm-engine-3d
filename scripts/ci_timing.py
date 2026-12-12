"""Read-only timing report for a completed CAD build attempt."""
import argparse
import json
import os
from datetime import datetime
from urllib.request import Request, urlopen

DEPS = {
    "detect-changes": (), "tests": ("detect-changes",),
    "build": ("detect-changes",), "collision": ("detect-changes",),
    "equivalence-reference": ("detect-changes",),
    "equivalence": ("detect-changes",),
    "incremental-equivalence": ("detect-changes",),
    "equivalence-compare": ("equivalence-reference", "equivalence",
                            "incremental-equivalence"),
    "frontend": ("detect-changes", "build"),
    "documentation": ("detect-changes",),
    "assemble": ("detect-changes", "tests", "build", "collision", "frontend",
                 "equivalence-compare", "documentation"),
}


def timestamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def duration(job):
    if job["conclusion"] == "skipped" or not job.get("started_at"):
        return 0
    return (timestamp(job["completed_at"]) -
            timestamp(job["started_at"])).total_seconds()


def summarize(jobs):
    groups = {}
    rows = []
    for job in jobs:
        name = job["name"]
        group = name.split(" (", 1)[0]
        if group not in DEPS or job["status"] != "completed":
            raise ValueError(f"Unknown or unfinished job: {name}")
        seconds = duration(job)
        if seconds < 0:
            raise ValueError(f"Negative duration: {name}")
        rows.append((name, job["conclusion"], seconds))
        if job["conclusion"] != "skipped" and job.get("started_at"):
            groups[group] = max(groups.get(group, 0), seconds)
    if not rows or not groups:
        raise ValueError("No executed jobs")
    paths = {}
    def visit(group):
        if group not in paths:
            previous = max((visit(dep) for dep in DEPS[group] if dep in groups),
                           default=(0, ()))
            paths[group] = (previous[0] + groups[group], previous[1] + (group,))
        return paths[group]
    critical = max(visit(group) for group in groups)
    executed = [j for j in jobs if j["conclusion"] != "skipped"
                and j.get("started_at")]
    span = (max(timestamp(j["completed_at"]) for j in executed) -
            min(timestamp(j["started_at"]) for j in executed)).total_seconds()
    return {"jobs": rows, "job_span_seconds": span,
            "runner_seconds": sum(row[2] for row in rows),
            "critical_seconds": critical[0], "critical_path": critical[1]}


def fetch_jobs(repo, run, attempt, token):
    jobs = []
    page = 1
    while True:
        url = (f"https://api.github.com/repos/{repo}/actions/runs/{run}"
               f"/attempts/{attempt}/jobs?per_page=100&page={page}")
        headers = {"Accept": "application/vnd.github+json",
                   "User-Agent": "bmm-ci-timing"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        with urlopen(Request(url, headers=headers), timeout=30) as response:
            data = json.load(response)
        jobs.extend(data["jobs"])
        if len(jobs) >= data["total_count"]:
            return jobs
        if not data["jobs"]:
            raise ValueError("Incomplete jobs pagination")
        page += 1


def markdown(report):
    lines = ["## CAD build timing", "",
             "| Job | Conclusion | Seconds |", "| --- | --- | ---: |"]
    for name, result, seconds in sorted(report["jobs"]):
        lines.append(f"| {name} | {result} | {seconds:.0f} |")
    lines.extend(["", f"Job span: {report['job_span_seconds']:.0f} s",
                  f"Sum of job durations: {report['runner_seconds']:.0f} s",
                  f"Dependency critical path: {report['critical_seconds']:.0f} s",
                  "Path: " + " → ".join(report["critical_path"]),
                  "", "Critical path uses executed job durations, not queue delays."])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("repo")
    parser.add_argument("run", type=int)
    parser.add_argument("--attempt", type=int, default=1)
    parser.add_argument("--baseline", type=int)
    parser.add_argument("--baseline-attempt", type=int, default=1)
    args = parser.parse_args()
    token = os.getenv("GH_TOKEN")
    report = summarize(fetch_jobs(args.repo, args.run, args.attempt, token))
    print(markdown(report))
    if args.baseline:
        baseline = summarize(fetch_jobs(args.repo, args.baseline,
                                        args.baseline_attempt, token))
        print("\n## Comparison (current minus baseline)")
        for key in ("job_span_seconds", "runner_seconds", "critical_seconds"):
            print(f"- {key}: {report[key] - baseline[key]:+.0f} s")
        print("Compare equivalent routes and record cache state separately.")


if __name__ == "__main__":
    main()

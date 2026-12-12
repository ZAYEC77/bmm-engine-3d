"""Fail-closed CI routing contract, independent of the workflow expressions."""
import json
import os

JOBS = frozenset(("detect-changes", "tests", "build", "collision", "frontend",
                  "equivalence-compare", "documentation"))
MODES = frozenset(("docs", "frontend", "full"))


def validate(mode, event, results):
    if mode not in MODES or (event != "pull_request" and mode != "full"):
        raise ValueError("Invalid CI mode/event combination")
    if set(results) != JOBS:
        raise ValueError("Unexpected or missing job results")
    required = {"detect-changes"}
    if mode == "docs":
        required.add("documentation")
    else:
        required.update(("build", "collision", "frontend"))
    if mode == "full":
        required.add("tests")
        if event == "pull_request":
            required.add("equivalence-compare")
    for job in sorted(JOBS):
        expected = "success" if job in required else "skipped"
        if results[job] != expected:
            raise ValueError(f"{job}: expected {expected}, got {results[job]}")


def main():
    mode = os.environ["PLAN"]
    results = {job: data["result"] for job, data in
               json.loads(os.environ["RESULTS"]).items()}
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
        print("## CI acceptance", file=summary)
        print(f"Route: `{mode}`", file=summary)
        print("| Job | Result |\n| --- | --- |", file=summary)
        for job, result in sorted(results.items()):
            print(f"| {job} | {result} |", file=summary)
        try:
            validate(mode, os.environ["EVENT"], results)
        except ValueError:
            print("\nAcceptance: FAILED", file=summary)
            raise
        print("\nAcceptance: PASSED", file=summary)


if __name__ == "__main__":
    main()

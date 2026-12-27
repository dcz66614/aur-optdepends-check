#!/usr/bin/env python3
"""Verify P146 establishment consistency against study summaries."""
import json, os, subprocess, sys

EST = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDY = os.path.join(EST, "study")

def main():
    pilot = json.load(open(os.path.join(STUDY, "summary.json")))
    main_s = json.load(open(os.path.join(STUDY, "main", "summary.json")))
    checks = []
    checks.append(("pilot GO", pilot["GO"] is True))
    checks.append(("pilot F=3", pilot["pilot_counts"] == {"F": 3, "N": 33, "U": 0}))
    checks.append(("main PASS", main_s["PASS"] is True))
    checks.append(("main F=22/240", main_s["counts"] == {"F": 22, "N": 218, "U": 0}))
    for rel in ["README.md", "RESULTS_SUMMARY.md", "paper/paper.tex",
                "src/aur_optdepends_check.py", "tests/test_cli.py", "BRIEF_R3.md"]:
        checks.append((f"exists {rel}", os.path.exists(os.path.join(EST, rel))))
    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s",
                        os.path.join(EST, "tests")], capture_output=True, text=True, timeout=300)
    checks.append(("unit tests pass", r.returncode == 0))
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    print(f"{sum(ok for _, ok in checks)}/{len(checks)} checks pass")
    return 0 if all(ok for _, ok in checks) else 1

if __name__ == "__main__":
    sys.exit(main())

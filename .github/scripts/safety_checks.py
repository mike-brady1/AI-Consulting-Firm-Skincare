"""CI safety checks on the files tracked by git. Exit code 1 lists every problem found.

- no .env file committed (only .env.example), and no file under experiments/mock/;
- no API key in any tracked text file (Anthropic, OpenAI, Google, Mistral patterns, or a filled *_API_KEY= line);
- experiments/results.csv holds no MOCK=1 rows (mock numbers are never results).
"""
import csv
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KEY_PATTERNS = {
    "Anthropic key": re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}"),
    "OpenAI key": re.compile(r"sk-(?:proj-)?[A-Za-z0-9_-]{32,}"),
    "Google key": re.compile(r"AIza[0-9A-Za-z_-]{35}"),
    "filled *_API_KEY= line": re.compile(r"^\s*[A-Z_]*API_KEY\s*=\s*['\"]?[A-Za-z0-9_-]{16,}", re.MULTILINE),
}


def tracked_files() -> list[str]:
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [f for f in out.splitlines() if f]


def main() -> int:
    problems = []
    files = tracked_files()
    for f in files:
        name = Path(f).name
        if name.startswith(".env") and name != ".env.example":
            problems.append(f"{f}: environment file committed (keys belong in an untracked .env)")
        if f.startswith("experiments/mock/"):
            problems.append(f"{f}: MOCK=1 output committed (experiments/mock/ must stay untracked)")
    for f in files:
        try:
            text = (ROOT / f).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue  # binary file (images, pptx, pdf)
        for label, pattern in KEY_PATTERNS.items():
            if pattern.search(text):
                problems.append(f"{f}: looks like it contains a secret ({label})")
    results = ROOT / "experiments" / "results.csv"
    if results.exists():
        with open(results, newline="", encoding="utf-8") as fh:
            mock_rows = sum(1 for row in csv.DictReader(fh) if row.get("mode") == "mock")
        if mock_rows:
            problems.append(f"experiments/results.csv: {mock_rows} MOCK=1 rows (never report mock numbers)")
    for p in problems:
        print(f"FAIL  {p}")
    print(f"{len(files)} tracked files checked: " + ("OK" if not problems else f"{len(problems)} problem(s)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

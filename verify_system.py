"""IKSF Zero-Mistake Verification Gate.

Runs all checks: Python backend tests, Next.js typecheck, Next.js build.
Guarantees working code with evidence before declaring completion.
"""

from __future__ import annotations

import os
import subprocess
import sys

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def run_step(name: str, cmd: str, cwd: str = ".") -> bool:
    """Execute one verification step and stream bounded output on failure."""
    print(f"\n{'=' * 60}")
    print(f" [RUNNING] {name}")
    print(f" Directory: {cwd} | Command: {cmd}")
    print(f"{'=' * 60}")

    if not os.path.exists(cwd):
        print(f" [!] Directory not found: {cwd}")
        return False

    res = subprocess.run(
        cmd,
        cwd=cwd,
        shell=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    if res.returncode != 0:
        print(f" [FAILED] {name} exited with code {res.returncode}")
        if res.stdout:
            print("\n--- STDOUT ---\n" + res.stdout[-2000:])
        if res.stderr:
            print("\n--- STDERR ---\n" + res.stderr[-2000:])
        return False

    print(f" [SUCCESS] {name} passed cleanly!")
    return True


def main() -> None:
    root = os.path.dirname(os.path.abspath(__file__))
    web_dir = os.path.join(root, "web")
    backend_dir = os.path.join(root, "backend")

    if os.path.exists(web_dir) and not os.path.exists(os.path.join(web_dir, "node_modules")):
        print("\n[*] node_modules missing in web/. Running npm install first...")
        if not run_step("Web Dependencies Installation", "npm install", web_dir):
            sys.exit(1)

    steps: list[tuple[str, str, str]] = [
        ("Python Backend Tests", f"{sys.executable} -m pytest", backend_dir),
        ("Next.js TypeScript Check", "npm run typecheck", web_dir),
        ("Next.js Production Build", "npm run build", web_dir),
    ]

    failures: list[str] = []
    for name, cmd, cwd in steps:
        if not run_step(name, cmd, cwd):
            failures.append(name)

    print(f"\n{'=' * 60}")
    if failures:
        print(f" [FAILED] System verification found {len(failures)} failure(s):")
        for failure in failures:
            print(f"   - {failure}")
        print(" Fix the issues above before claiming completion.")
        sys.exit(1)

    print(" [ALL PASSED] Zero mistakes verified. Ready for deployment!")
    sys.exit(0)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Claude Code Stop hook: run the e2e suite when app code changed since its last run.

It fingerprints the contents of frontend/, backend/ and e2e/ (tracked and untracked,
ignoring .gitignore'd files). When the fingerprint differs from the last passing run,
it runs `npm test` in e2e/. A failure blocks the stop and hands Claude the output.
If the same code already failed and Claude is stopping again, it does not rerun.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WATCHED = ["frontend", "backend", "e2e"]
STATE_FILE = ROOT / ".git" / "e2e-stop-hook.json"
TEST_TIMEOUT_SECONDS = 540
TEST_OUTPUT_CHARS = 6000
SETUP_OUTPUT_CHARS = 1500


def git(*args: str, stdin: str | None = None) -> str:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, input=stdin, capture_output=True, text=True, check=True
    )
    return result.stdout


def fingerprint() -> str:
    listed = git("ls-files", "-co", "--exclude-standard", "--", *WATCHED).splitlines()
    paths = sorted(path for path in set(listed) if (ROOT / path).is_file())
    hashes = git("hash-object", "--stdin-paths", stdin="\n".join(paths) + "\n") if paths else ""
    digest = hashlib.sha256()
    for path, blob in zip(paths, hashes.splitlines()):
        digest.update(f"{path}\0{blob}\n".encode())
    return digest.hexdigest()


def load_state() -> dict:
    try:
        return json.loads(STATE_FILE.read_text())
    except (OSError, ValueError):
        return {}


def save_state(state: dict) -> None:
    STATE_FILE.write_text(json.dumps(state))


def emit(payload: dict) -> None:
    print(json.dumps(payload))


def docker_ready() -> bool:
    try:
        subprocess.run(["docker", "info"], capture_output=True, check=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return False
    return True


def run_suite() -> tuple[bool, str]:
    try:
        result = subprocess.run(
            ["npm", "test"],
            check=False,
            cwd=ROOT / "e2e",
            capture_output=True,
            text=True,
            timeout=TEST_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return False, f"npm test did not finish within {TEST_TIMEOUT_SECONDS} seconds."
    # Playwright reports on stdout; stderr mostly holds Docker progress, but also build errors.
    output = result.stdout[-TEST_OUTPUT_CHARS:] + "\n--- stderr ---\n" + result.stderr[-SETUP_OUTPUT_CHARS:]
    return result.returncode == 0, output


def main() -> int:
    hook_input = json.loads(sys.stdin.read() or "{}")
    current = fingerprint()
    state = load_state()
    if state.get("passed") == current:
        return 0
    if state.get("failed") == current and hook_input.get("stop_hook_active"):
        emit({"systemMessage": "E2E tests still fail for this code; not rerunning."})
        return 0
    if not (ROOT / "e2e" / "node_modules").is_dir():
        emit({"systemMessage": "E2E tests skipped: run `npm install` in e2e/ first."})
        return 0
    if not docker_ready():
        emit({"systemMessage": "E2E tests skipped: Docker is not running."})
        return 0
    passed, output = run_suite()
    if passed:
        save_state({"passed": current})
        emit({"systemMessage": "E2E tests passed."})
        return 0
    save_state({"passed": state.get("passed"), "failed": current})
    reason = "The end-to-end tests failed after your code changes. Fix them.\n\n" + output
    emit({"decision": "block", "reason": reason})
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Runs tests/summary_test.html (the summary sentences of index.html) in a headless browser.
Skipped when no Edge or Chrome is installed. Run: python -m pytest"""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
CANDIDATES = [
    os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
    os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
    os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
    shutil.which("chromium") or "", shutil.which("google-chrome") or "",
]
BROWSER = next((c for c in CANDIDATES if c and Path(c).exists()), None)


def chrome_sandbox_args():
    if os.environ.get("GITHUB_ACTIONS"):
        return ["--no-sandbox"]
    geteuid = getattr(os, "geteuid", None)
    return ["--no-sandbox"] if geteuid is not None and geteuid() == 0 else []


def test_sandbox_args_without_geteuid(monkeypatch):
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.delattr(os, "geteuid", raising=False)
    assert chrome_sandbox_args() == []


@pytest.mark.skipif(BROWSER is None, reason="no headless browser available")
def test_summary_sentences_follow_the_data():
    page = (ROOT / "tests" / "summary_test.html").resolve().as_uri()
    # Chrome's sandbox cannot start on GitHub's Linux runners; the page is a local file of this repository.
    sandbox = chrome_sandbox_args()
    run = subprocess.run([BROWSER, "--headless=new", "--disable-gpu", *sandbox, "--virtual-time-budget=5000",
                          "--dump-dom", page], capture_output=True, text=True, encoding="utf-8", timeout=120)
    result = re.search(r'<pre id="out">(.*?)</pre>', run.stdout, re.S)
    assert result, f"test page did not run: {run.stderr[-1500:]}"
    assert result.group(1).strip() == "PASS", result.group(1)

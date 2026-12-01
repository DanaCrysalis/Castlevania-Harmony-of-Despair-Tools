"""Render docs/guide/guide.html to "docs/HoD Level Editor Guide.pdf" with Edge (or Chrome) in headless mode.

  python tools/make_guide.py

Headless Edge sometimes exits without writing the PDF, and its crash reporter can hold the throwaway profile for a
moment after it exits, so: up to three tries until the file really changes, and the profile is removed patiently.
"""
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "docs", "guide", "guide.html")
OUT = os.path.join(ROOT, "docs", "HoD Level Editor Guide.pdf")
BROWSERS = [os.path.join(os.environ.get(v, ""), *p) for v in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")
            for p in (("Microsoft", "Edge", "Application", "msedge.exe"), ("Google", "Chrome", "Application", "chrome.exe"))]


def digest(path):
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


ANNEXES = [   # (begin marker in guide.html, end marker, fragment): the block between the markers is refreshed
    ("<!-- annex:ai-reference ", "<!-- /annex:ai-reference -->",
     os.path.join(ROOT, "docs", "research", "ai_reference", "annex_ai_reference.html")),   # tools/docs_ai_reference.py
    ("<!-- chapter:new-enemy ", "<!-- /chapter:new-enemy -->",
     os.path.join(ROOT, "docs", "research", "new_enemy_walkthrough", "guide_chapter.html")),   # the Enemy Maker session's
]


def rebase_images(body, frag):
    """A fragment's relative image paths are relative to its own folder: make them relative to guide.html's."""
    rel = os.path.relpath(os.path.dirname(frag), os.path.dirname(SRC)).replace(os.sep, "/")
    def fix(m):
        url = m.group(2)
        if re.match(r"^(?:[a-z]+:|/|#)", url, re.I):
            return m.group(0)
        return m.group(1) + rel + "/" + url + m.group(3)
    return re.sub(r'(\bsrc=")([^"]+)(")', fix, body)


def refresh_annexes():
    """Put each annex or chapter fragment's current text between its markers in guide.html (only when it changed)."""
    with open(SRC, encoding="utf-8", newline="") as f:
        html = f.read()
    new = html
    for begin, end, frag in ANNEXES:
        i = new.find(begin)
        j = new.find(end, i)
        if i < 0 or j < 0 or not os.path.isfile(frag):
            if i >= 0:
                print("not refreshed (end marker or fragment missing):", os.path.basename(frag))
            continue
        i = new.index("\n", i) + 1   # (after the begin marker's line)
        with open(frag, encoding="utf-8") as f:
            body = rebase_images(f.read().replace("\r\n", "\n").strip() + "\n", frag)
        new = new[:i] + body + new[j:]
    if new != html:
        with open(SRC, "w", encoding="utf-8", newline="") as f:
            f.write(new)
        print("guide.html: annexes refreshed")


def main():
    refresh_annexes()
    browser = next((b for b in BROWSERS if os.path.isfile(b)), None)
    if not browser:
        raise SystemExit("needs Microsoft Edge or Google Chrome")
    before = digest(OUT)
    written = False
    for _ in range(3):
        profile = tempfile.mkdtemp(prefix="hod-guide-pdf-")   # (system temp: a straggler never lands in the repo)
        try:
            subprocess.run([browser, "--headless=new", "--disable-gpu", "--user-data-dir=" + profile, "--no-pdf-header-footer",
                            "--print-to-pdf=" + OUT, "file:///" + SRC.replace(os.sep, "/")], capture_output=True, timeout=180)
            for _ in range(60):   # the browser's main process can exit before its child has finished writing the file
                if digest(OUT) not in (None, before):
                    written = True
                    break
                time.sleep(0.5)
        finally:
            for _ in range(40):
                shutil.rmtree(profile, ignore_errors=True)
                if not os.path.exists(profile):
                    break
                time.sleep(0.5)
        if written:
            break
    print(OUT, os.path.getsize(OUT) if written else "NOT WRITTEN (unchanged)")


if __name__ == "__main__":
    main()

"""Populate external/rexglue-sdk/thirdparty/* at the commits pinned by the runtime branch.

The runtime tree is exported with `git archive`, which leaves submodule folders empty.
Each submodule is shallow-fetched at its exact pinned commit into its (empty) folder.
"""
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.join(ROOT, "external", "Harmony-of-Despair")
SDK = os.path.join(ROOT, "external", "rexglue-sdk")
BRANCH = "origin/rexglue-sdk/windows-private-lan"


def git(*args, cwd=REPO):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def main():
    pins = {}
    for line in git("ls-tree", "-r", BRANCH).splitlines():
        mode, kind, sha, path = line.split(None, 3)
        if mode == "160000":
            pins[path] = sha
    urls = {}
    path = None
    for line in git("show", BRANCH + ":.gitmodules").splitlines():
        line = line.strip()
        if line.startswith("path ="):
            path = line.split("=", 1)[1].strip()
        elif line.startswith("url =") and path:
            urls[path] = line.split("=", 1)[1].strip()
    for path, sha in sorted(pins.items()):
        dest = os.path.join(SDK, *path.split("/"))
        os.makedirs(dest, exist_ok=True)
        if os.listdir(dest):
            print("skip (not empty)", path)
            continue
        try:
            git("init", "-q", cwd=dest)
            git("remote", "add", "origin", urls[path], cwd=dest)
            git("fetch", "-q", "--depth", "1", "origin", sha, cwd=dest)
            git("checkout", "-q", "FETCH_HEAD", cwd=dest)
            print("ok", path, sha[:10])
        except subprocess.CalledProcessError as e:
            print("FAIL", path, e.stderr.strip()[:200])


if __name__ == "__main__":
    main()

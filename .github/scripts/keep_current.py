"""Keep a pull request branch mergeable into the upstream main branch.

Usage: keep_current.py UPSTREAM_REF   (run on the checked out PR branch)

Exit 0, prints "unchanged": the branch merges cleanly and needs no push.
Exit 0, prints "updated":   main was merged in and the source count fixed.
Exit 1: a real conflict, a person has to look at it.
"""

import re
import subprocess
import sys
from pathlib import Path

REGISTRY = "app/providers/material/registry.py"
COUNT_TEST = "test/services/test_material_registry.py"
COUNT = re.compile(r"(len\(MATERIAL_PROVIDERS\) == )(\d+)")


def git(*args, check=True):
    return subprocess.run(["git", *args], check=check, capture_output=True, text=True)


def main():
    upstream = sys.argv[1]
    merged = git("merge-tree", "--write-tree", "--name-only", "--no-messages", "HEAD", upstream, check=False)
    tree, *conflicts = merged.stdout.split("\n")
    if merged.returncode:
        print("conflict: " + " ".join(name for name in conflicts if name))
        return 1

    sources = git("show", f"{tree}:{REGISTRY}").stdout.count("    MaterialProviderSpec(")
    match = COUNT.search(git("show", f"{tree}:{COUNT_TEST}").stdout)
    if not sources or not match:
        print("the registry or its count test has changed shape")
        return 1
    if int(match.group(2)) == sources:
        print("unchanged")
        return 0

    git("merge", "--no-ff", "--no-commit", upstream)
    path = Path(COUNT_TEST)
    path.write_text(COUNT.sub(rf"\g<1>{sources}", path.read_text(encoding="utf-8")), encoding="utf-8")
    git("add", COUNT_TEST)
    git("commit", "-m", "Merge upstream main and update the material source count")
    print("updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())

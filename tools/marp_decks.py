"""Build tracked and untracked Marp decks, preserving their relative paths."""

import os
from pathlib import Path
import re
import subprocess
import sys


def is_deck(path):
    if path.is_symlink() or not path.is_file():
        return False
    with path.open(encoding="utf-8-sig") as source:
        if source.readline().rstrip() != "---":
            return False
        enabled = False
        for line in source:
            line = line.rstrip()
            if line in ("---", "..."):
                return enabled
            if re.fullmatch(r"marp:\s*true(?:\s+#.*)?", line):
                enabled = True
    return False


def main(marp):
    files = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "*.md"]
    )
    for name in sorted(set(files.split(b"\0")) - {b""}):
        source = Path(os.fsdecode(name))
        if not is_deck(source):
            continue
        pdf = Path("bin/deck") / source.with_suffix(".pdf")
        pdf.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([*marp, "./" + str(source), "--pdf", "--allow-local-files",
                        "-o", str(pdf)], check=True)


if __name__ == "__main__":
    main(sys.argv[1:])

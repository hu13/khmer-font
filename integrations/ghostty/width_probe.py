"""Run inside an isolated Ghostty to measure individual Khmer group widths."""
import hashlib
import json
import os
from pathlib import Path
import sys
import termios
import time
import tty

from corpus import SHA256
from fixture import column


def groups(source):
    data = Path(source).read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("Expected the pinned KTE corpus")
    return [row["expected"]["clusters"] for row in json.loads(data)]


def khmer(s):
    return 0x1780 <= ord(s[0]) <= 0x17FF or 0x19E0 <= ord(s[0]) <= 0x19FF


if __name__ == "__main__":
    samples = groups(sys.argv[1])
    widths = {}
    time.sleep(0.6)
    saved = termios.tcgetattr(0)
    try:
        tty.setraw(0)
        for s in sorted({s for row in samples for s in row if khmer(s)}):
            os.write(1, b"\r\033[2KA" + s.encode() + b"B")
            widths[s] = column() - 2
    finally:
        termios.tcsetattr(0, termios.TCSANOW, saved)
    Path(sys.argv[2]).write_text(json.dumps(widths, ensure_ascii=False))

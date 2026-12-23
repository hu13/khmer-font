"""Display only fixed fixtures and record the terminal's cursor reports."""
import json
import os
from pathlib import Path
import re
import select
import sys
import termios
import time
import tty


def column():
    os.write(1, b"\x1b[6n")
    response = b""
    for _ in range(24):
        if not select.select([0], [], [], 1)[0]:
            break
        response += os.read(0, 1)
        if response.endswith(b"R"):
            break
    match = re.fullmatch(rb"\x1b\[(\d+);(\d+)R", response)
    if not match:
        raise RuntimeError("Expected a cursor position report")
    return int(match[2]) - 1


def main():
    time.sleep(0.5)
    report = {"size": list(os.get_terminal_size()), "columns": []}
    saved = termios.tcgetattr(0)
    try:
        tty.setraw(0)
        os.write(1, b"\x1b[2J\x1b[H")
        for line in ["Aក្រB", "សួស្តី ពិភពលោក", "ASCII only", "AកែB", "Aស្ត្រីB"]:
            positions = []
            for ch in line:
                os.write(1, ch.encode())
                positions.append(column())
            report["columns"].append(positions)
            os.write(1, b"\r\n")
    finally:
        termios.tcsetattr(0, termios.TCSANOW, saved)
    print("Aក្រB", end="", flush=True)
    Path(sys.argv[1]).write_text(json.dumps(report) + "\n")
    time.sleep(int(sys.argv[2]))


if __name__ == "__main__":
    main()

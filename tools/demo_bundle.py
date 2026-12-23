"""Package only the portable demo files, never local captures or logs."""
import json
from pathlib import Path
import re
import sys
import zipfile


def viewer(path, variable, expected):
    data = path.read_bytes()
    html = data.decode()
    if any(s in html for s in ("file://", "/Users/", "/private/tmp/")):
        raise ValueError(f"Local path in {path}")
    payload = html.split(f"const {variable}=", 1)[1]
    panels, _ = json.JSONDecoder().raw_decode(payload)
    if len(panels) != expected or any(len(pages) != 4 for pages in panels.values()):
        raise ValueError(f"Incomplete demo in {path}")
    return data


def main(styles, comparison):
    deck = Path("presentation.md").read_text()
    files = {
        "styles.html": viewer(styles, "data", 12),
        "four-way.html": viewer(comparison, "panels", 8),
        "presentation.pdf": Path("bin/deck/presentation.pdf").read_bytes(),
        "presentation.md": deck.encode(),
        "README.txt": (
            "Extract the ZIP and open styles.html or four-way.html in a browser.\n"
            "All samples are embedded. No server, fonts or network access are required.\n"
            "The style views are offline references. Only the Ghostty panels are live captures.\n"
            "Open presentation.pdf for the slides. To rebuild from the extracted directory, run\n"
            "npx --yes @marp-team/marp-cli@4.5.1 presentation.md --pdf --allow-local-files\n"
        ).encode(),
    }
    images = re.findall(r'!\[[^\]]*\]\((docs/presentation/[\w.-]+\.png)\)', deck)
    if len(images) != deck.count("!["):
        raise ValueError("Every slide image must be a local PNG under docs/presentation")
    for image in images:
        files[image] = Path(image).read_bytes()
    target = Path("bin/khmer-rendering.zip")
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    print(f"{target} ({len(files)} files)")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))

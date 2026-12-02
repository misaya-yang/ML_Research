"""Build two ungraded reader packets from the original five patches and their base tree."""

from pathlib import Path
from urllib.request import urlopen
import argparse
import hashlib
import json
import re


BASE = "6ed769d58d89380ebaa1ef52b300691eefda8928"


def dump(path, obj):
    with path.open("x") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("trajectory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    data = json.loads(args.trajectory.read_text())
    prompt = data["messages"][1]["content"]
    issue = re.findall(r"<issue>(.*?)</issue>", prompt, re.S)[-1].strip()
    options = {str(c["sample_index"]): c["patch"] for c in data["candidates"]}
    assert set(options) == set("01234")
    dump(args.output/"brief.json", {"issue": issue, "candidates": options})
    base_files = {}
    for name, limit in [("CHANGES.rst", 28), ("docs/whatsnew/index.rst", 35),
                        ("astropy/version.py", 38), ("docs/whatsnew/5.2.rst", 24)]:
        url = f"https://raw.githubusercontent.com/astropy/astropy/{BASE}/{name}"
        with urlopen(url, timeout=15) as response:
            raw = response.read()
        base_files[name] = {"url": url, "sha256_full": hashlib.sha256(raw).hexdigest(),
                            "lines_from_start": raw.decode().splitlines()[:limit]}
    old_test = re.findall(r"<test>(.*?)</test>", data["messages"][6]["content"], re.S)[-1]
    dump(args.output/"materials.json", {"base_commit": BASE, "base_files": base_files,
         "archived_selector_generated_test": old_test,
         "archived_execution_report": data["messages"][7]["content"]})


if __name__ == "__main__":
    main()

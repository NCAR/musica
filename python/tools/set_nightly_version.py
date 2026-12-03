"""Add a .devN suffix to the musica version in pyproject.toml.

Usage: python python/tools/set_nightly_version.py dev20261203
"""

import re
import sys
from pathlib import Path

suffix = sys.argv[1]
if not re.fullmatch(r"dev[0-9]+", suffix):
    sys.exit(f"The suffix must look like dev20261203, not '{suffix}'")

path = Path(__file__).resolve().parents[2] / "pyproject.toml"
text = path.read_text()
text, count = re.subn(
    r"^(regex = 'musica VERSION[^\n]*)$",
    rf'\1\nresult = "{{value}}.{suffix}"',
    text,
    count=1,
    flags=re.MULTILINE,
)
if count != 1:
    sys.exit("pyproject.toml has no musica version regex")
path.write_text(text)
print(f"musica version suffix: .{suffix}")

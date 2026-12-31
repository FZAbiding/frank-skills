"""Return method signatures, status notes and file references from the pinned API docs."""

import argparse
from pathlib import Path
import re
import subprocess
import sys

parser = argparse.ArgumentParser()
parser.add_argument("method", help="例如 PCB_Net.getAllNets")
query = parser.parse_args().method
parts = re.fullmatch(r"([A-Za-z][A-Za-z0-9_]*)\.([A-Za-z][A-Za-z0-9_]*)", query)
if not parts:
    parser.error("请用类名.方法名查询")
resolver = Path(__file__).resolve().parents[3] / "scripts/upstream.py"
result = subprocess.run([sys.executable, resolver, "frank-pcb"], stdout=subprocess.PIPE, text=True)
if result.returncode:
    sys.exit(result.returncode)
doc = Path(result.stdout.strip()) / "references/classes" / (parts[1] + ".md")
if not doc.is_file():
    sys.exit(f"请从 references/_index.md 核实类名 {parts[1]}")
text = doc.read_text(encoding="utf-8")
found = False
for match in re.finditer(r"^## Signature\s+\x60{3}typescript\n(.*?)\n\x60{3}", text, re.M | re.S):
    if not re.search(r"\bfunction\s+" + re.escape(parts[2]) + r"\s*[(<]", match[1]):
        continue
    found = True
    print(f"{doc}:{text.count(chr(10), 0, match.start(1)) + 1}")
    context = text[text.rfind("\n# ", 0, match.start()):match.start()]
    for note in context.splitlines():
        if note.startswith("> "):
            print(note)
    print(match[1])
if not found:
    sys.exit(f"固定版本中未找到方法签名 {query}")

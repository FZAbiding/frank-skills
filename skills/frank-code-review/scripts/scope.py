"""Preview OCR scope and rules together. No model requests or review verdicts."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    choices = parser.add_mutually_exclusive_group()
    choices.add_argument("--from", dest="base", metavar="BASE")
    choices.add_argument("--commit")
    parser.add_argument("--to")
    args = parser.parse_args()
    if args.to is not None and not args.base:
        parser.error("--to 必须配合 --from 使用")
    root = Path(subprocess.check_output(["git", "-C", args.repo, "rev-parse", "--show-toplevel"],
                                        text=True).strip())

    def resolve(ref):
        return subprocess.check_output(["git", "--no-pager", "rev-parse", "--verify",
                                        "--end-of-options", ref + "^{commit}"], cwd=root, text=True).strip()

    refs = []
    if args.commit is not None:
        refs = ["--commit", resolve(args.commit)]
    if args.base is not None:
        refs = ["--from", resolve(args.base), "--to", resolve(args.to or "HEAD")]

    def delegate(action, *paths):
        cmd = ["ocr", "delegate", action, "--format", "json", *refs]
        if paths:
            cmd += ["--", *paths]
        return json.loads(subprocess.check_output(cmd, cwd=root, text=True,
                                                  env=dict(os.environ, OCR_NO_UPDATE="1")))

    preview = delegate("preview")
    paths = list(dict.fromkeys(item["path"] for item in preview["reviewable_files"]))
    groups = []
    for start in range(0, len(paths), 80):
        batch = paths[start:start + 80]
        result = delegate("rule", *batch)
        groups.append(result)
    print(json.dumps({"preview": preview, "rule-batches": groups}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError, KeyError, ValueError) as error:
        sys.exit(f"无法取得完整审查范围与规则 {error}")

#!/usr/bin/env python3
"""Check the YAML front matter of every design-md/*/DESIGN.md.

Agents and tools read this block, so a file whose block does not parse is
useless to them. Run from anywhere: python3 scripts/check_front_matter.py
Needs PyYAML. Files without front matter are skipped.
"""

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
TEXT_KEYS = ("name", "description")


class UniqueKeyLoader(yaml.SafeLoader):
    """SafeLoader that refuses a repeated key instead of keeping the last one."""


def _mapping(loader, node, deep=False):
    seen = set()
    for key_node, _ in node.value:
        key = loader.construct_object(key_node, deep=True)
        if key in seen:
            raise yaml.constructor.ConstructorError(None, None, f"repeated key {key!r}", key_node.start_mark)
        seen.add(key)
    return yaml.SafeLoader.construct_mapping(loader, node, deep)


UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)


def problems(text):
    """What is wrong with the front matter of one DESIGN.md; empty when it is fine."""
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        return []
    if "---" not in lines[1:]:
        return ["the front matter is never closed with ---"]
    block = "\n".join(lines[1 : lines.index("---", 1)])
    try:
        data = yaml.load(block, Loader=UniqueKeyLoader)
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        where = f"line {mark.line + 2}: " if mark else ""
        return [f"{where}{getattr(exc, 'problem', None) or exc}"]
    if not isinstance(data, dict):
        return ["the front matter is not a list of keys and values"]
    return [f"`{key}` is missing or empty" for key in TEXT_KEYS if not str(data.get(key) or "").strip()]


def main():
    files = sorted(ROOT.glob("design-md/*/DESIGN.md"))
    failed = 0
    for path in files:
        for problem in problems(path.read_text(encoding="utf-8")):
            print(f"{path.relative_to(ROOT)}: {problem}")
            failed += 1
    print(f"{len(files)} files checked, {failed} problem(s)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Path gate for scripts\\hf.cmd.

Validates every path argument of a HyperFrames CLI invocation:
- must resolve inside the Creative Studio project root (canonical)
- no path component between project root and target may be a
  reparse point (junction / symlink)
- output paths (may not exist yet) are validated via their parent

Usage: hf_path_check.py <PROJECT_ROOT> <arg> [arg ...]
Exit 0 = all paths OK, exit 1 = rejection (reason on stdout).
"""

import json
import os
import re
import stat
import sys


def is_reparse(path: str) -> bool:
    try:
        st = os.lstat(path)
        return bool(st.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    except OSError:
        return False


def canonical(path: str) -> str:
    return os.path.normcase(os.path.normpath(os.path.abspath(path)))


def check_inside_project(target: str, project_root: str) -> str | None:
    """Return error string or None if OK."""
    t = canonical(target)
    root = canonical(project_root)
    if t == root:
        return None
    if not t.startswith(root + os.sep):
        return f"path outside project: {target}"
    # walk components from root down to target, reject reparse points
    rel = os.path.relpath(t, root)
    current = root
    for part in rel.split(os.sep):
        current = os.path.join(current, part)
        if is_reparse(current):
            return f"path component is a junction/reparse point: {current}"
    return None


def main() -> int:
    if len(sys.argv) < 2:
        print(json.dumps({"ok": False, "error": "usage: hf_path_check.py PROJECT_ROOT <args>"}))
        return 1
    project_root = sys.argv[1]
    args = sys.argv[2:]
    errors = []
    checked = []
    i = 0
    while i < len(args):
        tok = args[i]
        value = None
        if tok.startswith("-"):
            # option with inline value (-c=dir / --output=dir)
            if "=" in tok:
                value = tok.split("=", 1)[1]
            # option whose value may be the next token (e.g. -o out.mp4):
            # validate the next token too if it is not a flag
            elif i + 1 < len(args) and not args[i + 1].startswith("-") and os.path.isdir(tok) is False and tok in ("-o", "--output", "-c", "--composition", "-i", "--input"):
                value = args[i + 1]
                i += 1
        else:
            # positional token: subcommands like "render" are not paths.
            # only validate tokens that look like a path.
            looks_like_path = (
                os.path.exists(tok)
                or os.sep in tok
                or "/" in tok
                or re.match(r"^[A-Za-z]:", tok)
                or tok in (".", "..")
            )
            value = tok if looks_like_path else None
        if value is not None and value not in checked:
            checked.append(value)
            target = value if os.path.exists(value) else os.path.join(os.path.dirname(os.path.abspath(value)), os.path.basename(value))
            err = check_inside_project(target, project_root)
            if err:
                errors.append(err)
        i += 1
    if errors:
        print(json.dumps({"ok": False, "errors": errors}, indent=2))
        return 1
    print(json.dumps({"ok": True, "checked": checked}))
    return 0


if __name__ == "__main__":
    sys.exit(main())

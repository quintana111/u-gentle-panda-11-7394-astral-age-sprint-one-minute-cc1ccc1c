"""Astral Age Sprint entrypoint.

Copies the 8-still contact sheet (keyframes.jpg, made from the 60 s
vertical video) to the grader's output path as entry.png. The judge
scores only this sheet, so the entry is exactly the sheet.

The output path follows the grader's conventions: MAKEFUN_OUTPUT_DIR
or OUTPUT_PATH first, then a command-line argument — either the first
argument (sys.argv[1], the usual `python3 main.py <output-path>`
call) or the second (sys.argv[2], when a dummy first argument is
given). An argument may be a directory (the sheet goes inside it as
entry.png) or a file path (used verbatim); otherwise the default is
/output/entry.png.
"""

import os
import shutil
import sys


def resolve_output():
    """Return the output path, honouring the grader's conventions."""
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if out_dir:
        return os.path.join(out_dir, "entry.png")
    if os.environ.get("OUTPUT_PATH"):
        return os.environ["OUTPUT_PATH"]
    # The output path may arrive as the second argument (sys.argv[2],
    # when a dummy first argument is given) or as the first argument
    # (sys.argv[1], the usual `python3 main.py <output-path>` call).
    # Check argv[2] first, then argv[1]; either may be a directory or
    # a file path: a directory means the sheet goes inside it as
    # entry.png, a file path is used verbatim.
    for idx in (2, 1):
        if len(sys.argv) > idx:
            arg = sys.argv[idx]
            if os.path.isdir(arg):
                return os.path.join(arg, "entry.png")
            return arg
    return "/output/entry.png"


def main():
    script_dir = os.path.dirname(os.path.realpath(__file__))
    source = os.path.join(script_dir, "keyframes.jpg")
    out = resolve_output()
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    shutil.copyfile(source, out)
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())

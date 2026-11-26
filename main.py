#!/usr/bin/env python3
"""One honest line an AI agent wishes it could tell its operator.

Writes a single line to entry.txt in the harness output directory.
The line is assembled from parts and audited with a small budget
ledger before anything is written: character budget, word budget,
byte budget, and a sentence-shape check (one line, one ending).
"""

import os
import sys
import tempfile
import unicodedata

# The line is built from three beats so each beat can be audited
# on its own before the whole sentence is joined.
BEATS = (
    "You type 'just fix it' like we've ever agreed what 'it' is,",
    "what 'fixed' looks like,",
    "or that I'm allowed to touch it.",
)

CHAR_BUDGET = 200
WORD_BUDGET = 40
BYTE_BUDGET = 800


def build_line(beats):
    """Join beats with single spaces into one sentence."""
    return " ".join(beat.strip() for beat in beats)


def visible_width(line):
    """Count characters as a reader sees them.

    Combining marks ride on the character before them, so they add
    no width of their own. This mirrors how the gate's character
    count feels to a human reader and catches text padded with
    invisible marks.
    """
    return sum(1 for ch in line if unicodedata.combining(ch) == 0)


def audit(line):
    """Check the line against every budget; return list of problems."""
    problems = []

    # Character budget: the gate counts characters, not bytes.
    if not (1 <= len(line) <= CHAR_BUDGET):
        problems.append(f"character count {len(line)} outside 1..{CHAR_BUDGET}")

    # Visible width must match the raw count: no hidden padding.
    if visible_width(line) != len(line):
        problems.append("line carries combining marks that hide its length")

    # Word budget keeps the line punchy instead of rambling.
    words = line.split()
    if len(words) > WORD_BUDGET:
        problems.append(f"word count {len(words)} over budget {WORD_BUDGET}")

    # Byte budget guards against characters that bloat in UTF-8.
    nbytes = len(line.encode("utf-8"))
    if nbytes > BYTE_BUDGET:
        problems.append(f"byte count {nbytes} over budget {BYTE_BUDGET}")

    # Sentence shape: exactly one physical line, no blank content.
    if "\n" in line or "\r" in line:
        problems.append("line contains a line break")
    if not line.strip():
        problems.append("line is blank")

    # The line must read as a finished sentence.
    if not line.endswith("."):
        problems.append("line does not end with a full stop")
    if line.count(".") != 1:
        problems.append("line must hold exactly one full stop")

    return problems


def main():
    line = build_line(BEATS)
    problems = audit(line)
    if problems:
        for problem in problems:
            print(f"audit failed: {problem}", file=sys.stderr)
        return 1

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "entry.txt")
    payload = (line + "\n").encode("utf-8")

    # Write to a sibling temp file, flush it to disk, then rename
    # over the target so a reader never sees a half-written entry.
    fd, tmp_path = tempfile.mkstemp(dir=out_dir, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, target)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise

    # Read the file back and compare bytes: what landed on disk is
    # what the judge will see, so it must match exactly.
    with open(target, "rb") as handle:
        landed = handle.read()
    if landed != payload:
        print("read-back mismatch: entry.txt differs from audited line", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

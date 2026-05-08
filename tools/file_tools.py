"""File I/O tools for agents — Storage interface of the OMC Container."""

from __future__ import annotations

import os

OUTPUT_DIR = "output"


def write_file(filename: str, content: str) -> str:
    """Write content to OUTPUT_DIR/filename. Creates directory if needed."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    # Sanitise: prevent path traversal
    safe_name = os.path.basename(filename)
    path = os.path.join(OUTPUT_DIR, safe_name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)
    return f"Written {len(content)} bytes to {path}"


def read_file(filename: str) -> str:
    """Read OUTPUT_DIR/filename. Returns content or an error string."""
    safe_name = os.path.basename(filename)
    path = os.path.join(OUTPUT_DIR, safe_name)
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    except FileNotFoundError:
        return f"File not found: {path}"

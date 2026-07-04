"""
File and folder organization tool.

Everything is sandboxed to BASE_DIR (set in .env). The agent can never
read, move, or delete anything outside that directory — every path is
resolved and checked before touching disk.
"""

import os
import shutil

BASE_DIR = os.path.abspath(os.environ.get("BASE_DIR", "./workspace"))
os.makedirs(BASE_DIR, exist_ok=True)


class PathEscapeError(Exception):
    pass


def _safe_path(rel_path: str) -> str:
    """Resolve a path relative to BASE_DIR and refuse to leave it."""
    full = os.path.abspath(os.path.join(BASE_DIR, rel_path))
    if not (full == BASE_DIR or full.startswith(BASE_DIR + os.sep)):
        raise PathEscapeError(f"Refused: '{rel_path}' resolves outside the allowed workspace.")
    return full


def list_files(path: str = ".") -> str:
    """List files and folders at a path inside the workspace."""
    try:
        full = _safe_path(path)
        if not os.path.exists(full):
            return f"Path not found: {path}"
        entries = sorted(os.listdir(full))
        if not entries:
            return f"'{path}' is empty."
        lines = []
        for e in entries:
            ep = os.path.join(full, e)
            kind = "dir" if os.path.isdir(ep) else "file"
            size = "" if kind == "dir" else f", {os.path.getsize(ep)} bytes"
            lines.append(f"- [{kind}] {e}{size}")
        return "\n".join(lines)
    except PathEscapeError as e:
        return str(e)


def read_file(path: str, max_chars: int = 4000) -> str:
    """Read a text file's contents (truncated for very large files)."""
    try:
        full = _safe_path(path)
        if not os.path.isfile(full):
            return f"Not a file: {path}"
        with open(full, "r", errors="ignore") as f:
            content = f.read(max_chars)
        return content
    except PathEscapeError as e:
        return str(e)


def create_folder(path: str) -> str:
    """Create a new folder inside the workspace."""
    try:
        full = _safe_path(path)
        os.makedirs(full, exist_ok=True)
        return f"Created folder: {path}"
    except PathEscapeError as e:
        return str(e)


def move_file(src: str, dest: str) -> str:
    """Move or rename a file/folder within the workspace."""
    try:
        src_full = _safe_path(src)
        dest_full = _safe_path(dest)
        if not os.path.exists(src_full):
            return f"Source not found: {src}"
        os.makedirs(os.path.dirname(dest_full), exist_ok=True)
        shutil.move(src_full, dest_full)
        return f"Moved '{src}' -> '{dest}'"
    except PathEscapeError as e:
        return str(e)


def summarize_folder(path: str = ".") -> str:
    """Give a quick overview of a folder: counts, types, largest files."""
    try:
        full = _safe_path(path)
        if not os.path.isdir(full):
            return f"Not a folder: {path}"

        file_count, dir_count, total_size = 0, 0, 0
        by_ext = {}
        largest = []

        for root, dirs, files in os.walk(full):
            dir_count += len(dirs)
            for fn in files:
                fp = os.path.join(root, fn)
                size = os.path.getsize(fp)
                total_size += size
                file_count += 1
                ext = os.path.splitext(fn)[1].lower() or "(no ext)"
                by_ext[ext] = by_ext.get(ext, 0) + 1
                largest.append((size, os.path.relpath(fp, full)))

        largest.sort(reverse=True)
        top_ext = sorted(by_ext.items(), key=lambda x: -x[1])[:5]

        lines = [
            f"{file_count} files, {dir_count} subfolders, {total_size / 1024:.1f} KB total",
            "Top file types: " + ", ".join(f"{ext} ({n})" for ext, n in top_ext),
            "Largest files:",
        ]
        for size, name in largest[:5]:
            lines.append(f"  - {name} ({size / 1024:.1f} KB)")
        return "\n".join(lines)
    except PathEscapeError as e:
        return str(e)

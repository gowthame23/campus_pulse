#!/usr/bin/env python3
"""Clean ephemeral build, test, and database artifacts from project directory."""

import os
import shutil
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

PROHIBITED_DIRS = {
    "__pycache__",
    ".pytest_cache",
    ".pytest_tmp",
    "test-results",
    "node_modules",
    ".next",
    "dist",
    "build",
    "backups",
    "attachments",
    "lost_found_photos",
    "test_attachments",
}

ALLOWED_DBS = {"data/campus_pulse_warehouse.db"}


def clean():
    count_dirs = 0
    count_files = 0
    for root, dirs, files in os.walk(PROJECT_ROOT, topdown=False):
        for d in list(dirs):
            if d in PROHIBITED_DIRS or d.startswith(".pytest_"):
                target = os.path.join(root, d)
                shutil.rmtree(target, ignore_errors=True)
                count_dirs += 1
                print(f"Removed directory: {os.path.relpath(target, PROJECT_ROOT)}")
        for f in files:
            path = os.path.join(root, f)
            rel = os.path.relpath(path, PROJECT_ROOT).replace(chr(92), "/")
            if (
                f.endswith((".pyc", ".pyo", "$py.class"))
                or f == "tsconfig.tsbuildinfo"
                or f.startswith("restore_pending.")
            ):
                try:
                    os.remove(path)
                    count_files += 1
                    print(f"Removed file: {rel}")
                except OSError:
                    pass
            elif f.endswith((".db", ".db-shm", ".db-wal")):
                if rel not in ALLOWED_DBS:
                    try:
                        os.remove(path)
                        count_files += 1
                        print(f"Removed db file: {rel}")
                    except OSError:
                        pass
    print(f"Clean complete: {count_dirs} directories, {count_files} files removed.")


if __name__ == "__main__":
    clean()

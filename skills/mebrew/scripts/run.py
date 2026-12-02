#!/usr/bin/env python3
"""Run MeBrew from a bundled skill or the development checkout."""
from pathlib import Path
import sys

folder = Path(__file__).resolve().parent
if not (folder / 'mebrew').is_dir():
    sys.path.insert(0, str(folder.parents[2]))

from mebrew.__main__ import main

if __name__ == '__main__':
    raise SystemExit(main())

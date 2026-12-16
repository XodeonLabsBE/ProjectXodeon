#!/usr/bin/env python3
"""
Compatibility launcher for the recovered ProjectXodeon Python bytecode.

The bytecode is the exact entry module recovered from the PyInstaller bundle.
The former pycdc output was intentionally replaced because its Python 3.12
support is incomplete and it can produce invalid or lossy source.
"""

from __future__ import annotations

from importlib.machinery import SourcelessFileLoader
import os
import sys
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path


BYTECODE_PATH = Path(__file__).with_name("hoofdprogramma.pyc")
MODULE_NAME = "_projectxodeon_recovered"
RECOVERED_DIR = Path(__file__).resolve().parent


def load_recovered_module():
    if not BYTECODE_PATH.is_file():
        raise RuntimeError(f"Missing recovered bytecode: {BYTECODE_PATH}")

    loader = SourcelessFileLoader(MODULE_NAME, str(BYTECODE_PATH))
    spec = spec_from_loader(MODULE_NAME, loader)
    if spec is None:
        raise RuntimeError("Could not create a module loader for the recovered bytecode")

    module = module_from_spec(spec)
    sys.modules[MODULE_NAME] = module
    loader.exec_module(module)
    return module


def main() -> int:
    previous_cwd = Path.cwd()
    try:
        os.chdir(RECOVERED_DIR)
        module = load_recovered_module()
        return int(module.main())
    finally:
        os.chdir(previous_cwd)


if __name__ == "__main__":
    raise SystemExit(main())

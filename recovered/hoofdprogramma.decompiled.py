#!/usr/bin/env python3
"""
Compatibility launcher for the recovered ProjectXodeon Python bytecode.

The bytecode is the exact entry module recovered from the PyInstaller bundle.
The former pycdc output was intentionally replaced because its Python 3.12
support is incomplete and it can produce invalid or lossy source.
"""

from __future__ import annotations

import os
import sys
from contextlib import contextmanager
from importlib.machinery import SourcelessFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
from types import ModuleType
from typing import Iterator


BYTECODE_PATH = Path(__file__).with_name("hoofdprogramma.pyc")
MODULE_NAME = "_projectxodeon_recovered"
RECOVERED_DIR = Path(__file__).resolve().parent


def load_recovered_module() -> ModuleType:
    if not BYTECODE_PATH.is_file():
        raise RuntimeError(f"Missing recovered bytecode: {BYTECODE_PATH}")

    loader = SourcelessFileLoader(MODULE_NAME, str(BYTECODE_PATH))
    spec = spec_from_loader(MODULE_NAME, loader)
    if spec is None:
        raise RuntimeError("Could not create a module loader for the recovered bytecode")

    module = module_from_spec(spec)
    sys.modules[MODULE_NAME] = module
    try:
        loader.exec_module(module)
    except BaseException:
        sys.modules.pop(MODULE_NAME, None)
        raise
    return module


@contextmanager
def working_directory(path: Path) -> Iterator[None]:
    previous_cwd = Path.cwd()
    try:
        os.chdir(path)
        yield
    finally:
        os.chdir(previous_cwd)


def main() -> int:
    try:
        with working_directory(RECOVERED_DIR):
            module = load_recovered_module()
            try:
                main_callable = getattr(module, "main", None)
                if not callable(main_callable):
                    raise RuntimeError("Recovered bytecode does not expose a callable main()")
                return int(main_callable())
            finally:
                sys.modules.pop(MODULE_NAME, None)
    finally:
        sys.modules.pop(MODULE_NAME, None)


if __name__ == "__main__":
    raise SystemExit(main())

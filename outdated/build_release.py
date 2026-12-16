#!/usr/bin/env python3
"""Build the Windows host executable and assemble a clean release ZIP."""
from __future__ import annotations

import argparse
import importlib.util
import os
import platform
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
EXE_DIR = PROJECT_ROOT / "build"
SOURCE_ROOT = PROJECT_ROOT
ENTRY_POINT = SOURCE_ROOT / "intern" / "hoofdprogramma.py"
EXECUTABLE = EXE_DIR / "ProjectXodeon.exe"
RELEASE_ARCHIVE = PROJECT_ROOT / "ProjectXodeon.zip"
DATA_FOLDERS = ("filesystem", "osc", "osl")
DOCUMENTATION = (
    "README.md",
    "fast_start.md",
    "ROADMAP.md",
    "PROJECTXODEON-DOCUMENTATIE.md",
    "OSL-OSC-MAKER-GUIDE.md",
)
IGNORED_NAMES = {"__pycache__", ".DS_Store", "Thumbs.db", "desktop.ini"}


def _copy_ignore(_directory: str, names: list[str]) -> set[str]:
    return {
        name for name in names
        if name in IGNORED_NAMES or name.endswith((".pyc", ".pyo"))
    }


def _reject_symlinks(directory: Path) -> None:
    if directory.is_symlink():
        raise RuntimeError(f"Release inputs must not be symbolic links: {directory}")
    for path in directory.rglob("*"):
        if path.is_symlink():
            raise RuntimeError(f"Release inputs must not contain symbolic links: {path}")


def build_executable() -> Path:
    if os.name != "nt":
        raise RuntimeError("Build the ProjectXodeon executable on Windows x64; PyInstaller does not cross-build Windows EXEs.")
    if struct.calcsize("P") != 8 or platform.machine().lower() not in {"amd64", "x86_64"}:
        raise RuntimeError("Build the ProjectXodeon executable with x64 Windows and 64-bit Python.")
    if importlib.util.find_spec("PyInstaller") is None:
        raise RuntimeError("PyInstaller is missing. Install the packages in requirements-build.txt first.")
    if not ENTRY_POINT.is_file():
        raise FileNotFoundError(f"Host entry point not found: {ENTRY_POINT}")

    EXE_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".projectxodeon-pyinstaller-", dir=EXE_DIR) as temporary:
        build_dir = Path(temporary)
        dist_dir = build_dir / "dist"
        subprocess.run(
            [
                sys.executable,
                "-m",
                "PyInstaller",
                "--noconfirm",
                "--onefile",
                "--console",
                "--name",
                "ProjectXodeon",
                "--distpath",
                str(dist_dir),
                "--workpath",
                str(build_dir / "work"),
                "--specpath",
                str(build_dir / "spec"),
                str(ENTRY_POINT),
            ],
            cwd=SOURCE_ROOT,
            check=True,
        )
        built = dist_dir / "ProjectXodeon.exe"
        if not built.is_file() or built.stat().st_size == 0:
            raise RuntimeError("PyInstaller completed without producing ProjectXodeon.exe.")
        _smoke_test(built, build_dir)
        temporary_executable = build_dir / "ProjectXodeon.exe"
        shutil.copy2(built, temporary_executable)
        os.replace(temporary_executable, EXECUTABLE)
    return EXECUTABLE


def _smoke_test(executable: Path, temporary_root: Path) -> None:
    run_directory = temporary_root / "smoke-test"
    run_directory.mkdir()
    result = subprocess.run(
        [str(executable)],
        input="help\nexit\n",
        cwd=run_directory,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=False,
    )
    if result.returncode != 0 or "ProjectXodeon" not in result.stdout or "plugin.list" not in result.stdout:
        output = (result.stdout + result.stderr)[-2000:]
        raise RuntimeError(f"ProjectXodeon executable smoke test failed (exit {result.returncode}):\n{output}")


def _copy_directory_contents(source: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    if source.is_symlink():
        raise RuntimeError(f"Release data folders must not be symbolic links: {source}")
    if not source.exists():
        return
    if not source.is_dir():
        raise RuntimeError(f"Expected a folder for release data: {source}")
    _reject_symlinks(source)
    shutil.copytree(source, destination, dirs_exist_ok=True, ignore=_copy_ignore)


def stage_release(package_root: Path, executable: Path) -> None:
    if not executable.is_file():
        raise FileNotFoundError(f"ProjectXodeon.exe is missing: {executable}")
    for name in DOCUMENTATION:
        if not (PROJECT_ROOT / name).is_file():
            raise FileNotFoundError(f"Release documentation is missing: {PROJECT_ROOT / name}")

    package_root.mkdir(parents=True)
    shutil.copy2(executable, package_root / "ProjectXodeon.exe")
    for name in DATA_FOLDERS:
        _copy_directory_contents(PROJECT_ROOT / name, package_root / name)
    for name in DOCUMENTATION:
        shutil.copy2(PROJECT_ROOT / name, package_root / name)


def write_release_archive(package_root: Path, archive_path: Path) -> None:
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_archive: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix=".ProjectXodeon-", suffix=".zip", dir=archive_path.parent, delete=False
        ) as temporary:
            temporary_archive = Path(temporary.name)
        with zipfile.ZipFile(
            temporary_archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
        ) as archive:
            archive.writestr("ProjectXodeon/", "")
            for path in sorted(package_root.rglob("*")):
                relative = Path("ProjectXodeon") / path.relative_to(package_root)
                archive_name = relative.as_posix()
                if path.is_dir():
                    archive.writestr(archive_name.rstrip("/") + "/", "")
                elif path.is_file():
                    archive.write(path, archive_name)
        with zipfile.ZipFile(temporary_archive) as archive:
            if archive.testzip() is not None:
                raise RuntimeError("The generated release ZIP failed its integrity check.")
            names = set(archive.namelist())
            required = {
                "ProjectXodeon/ProjectXodeon.exe",
                *(f"ProjectXodeon/{folder}/" for folder in DATA_FOLDERS),
            }
            missing = required - names
            if missing:
                raise RuntimeError(f"The release ZIP is missing required entries: {', '.join(sorted(missing))}")
        os.replace(temporary_archive, archive_path)
    finally:
        if temporary_archive is not None:
            temporary_archive.unlink(missing_ok=True)


def package_release() -> Path:
    with tempfile.TemporaryDirectory(prefix=".projectxodeon-release-", dir=PROJECT_ROOT) as temporary:
        package_root = Path(temporary) / "ProjectXodeon"
        stage_release(package_root, EXECUTABLE)
        write_release_archive(package_root, RELEASE_ARCHIVE)
    return RELEASE_ARCHIVE


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--package-only",
        action="store_true",
        help="Create the ZIP from an already-built ProjectXodeon.exe without rebuilding it.",
    )
    args = parser.parse_args()
    if not args.package_only:
        print(f"Building the Windows executable from {ENTRY_POINT} ...")
        print(f"Built: {build_executable()}")
    print(f"Release ZIP: {package_release()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

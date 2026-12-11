#!/usr/bin/env python3
"""Self-contained ProjectXodeon host for the terminal.

Sections follow the runtime flow: archive validation, command parsing, process
management, registry and plugin operations, OSC execution, then the CLI.
"""
from __future__ import annotations

import json
import hashlib
import math
import os
import queue
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import uuid
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
from pathlib import Path, PurePosixPath
from typing import Any

# Paths and protocol limits
ROOT = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parents[1]
)
INTERNAL_DIR = ROOT / "intern"
PATH_CONFIG_FILE = ROOT / "paths.json"
PATH_ATTRIBUTES = {
    "path_filesystem": "filesystem_root",
    "path_OSC": "osc_directory",
    "path_OSL": "osl_directory",
}
PERMANENT_DIR = INTERNAL_DIR / "osl-roots"
REGISTRY_FILE = INTERNAL_DIR / "installed-osls.json"
REGISTRY_LOCK_FILE = INTERNAL_DIR / ".registry.lock"
TEMP_DIR = INTERNAL_DIR / "temp-osl"
FILESYSTEM_ENV = "PTP_FILESYSTEM_DIR"
PROJECTXODEON_FILESYSTEM_ENV = "PROJECTXODEON_FILESYSTEM_DIR"
LIBRARY_RE = re.compile(r"^[a-z][a-z0-9_-]*$")
COMMAND_RE = re.compile(r"^[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*$")
ARGUMENT_RE = re.compile(r"^[a-z][a-z0-9_]*$")
SUPPORTED_TYPES = {"string", "integer", "number", "boolean"}
MAX_ARCHIVE_BYTES = 100 * 1024 * 1024
MAX_ARCHIVE_FILES = 2000
MAX_PROTOCOL_LINE_CHARS = 1_000_000
STARTUP_TIMEOUT = 10.0
HEARTBEAT_TIMEOUT = 8.0
HEARTBEAT_INTERVAL_LIMIT = 2.0
OSL_STAGE_RENAME_RETRY_DELAYS = (0.05, 0.1, 0.2, 0.4, 0.8, 1.0) if os.name == "nt" else ()
PTP_PROTOCOL_VERSION = 3
MAX_COMPOSITION_DEPTH = 8
KNOWN_CAPABILITIES = {"commands", "compose", "parallel"}
REGISTRY_SCHEMA_VERSION = 3


# Errors and safe path handling
class PlatformError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class ProtocolError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def safe_archive_path(raw: str) -> PurePosixPath:
    """Validate an archive member path before it is written to disk."""
    normalized = raw.replace("\\", "/")
    path = PurePosixPath(normalized)
    if (not normalized or normalized.startswith("/") or "\x00" in normalized
            or re.match(r"^[a-zA-Z]:", normalized)
            or any(part in ("", ".", "..") for part in normalized.split("/"))):
        raise PlatformError("invalid_archive", f"Ongeldig pad in OSL-archief: {raw!r}.")
    return path


def prepare_user_directory(path: Path, label: str) -> Path:
    """Create and resolve a user-selected data directory."""
    try:
        path.mkdir(parents=True, exist_ok=True)
        resolved = path.resolve(strict=True)
        if not resolved.is_dir():
            raise PlatformError("invalid_path", f"{label} moet naar een map verwijzen.")
        return resolved
    except (OSError, RuntimeError) as exc:
        raise PlatformError("invalid_path", f"{label} kon niet als map worden gebruikt: {exc}.") from exc


def load_configured_paths() -> dict[str, Path | None]:
    default_paths = {
        "path_filesystem": ROOT / "filesystem",
        "path_OSC": ROOT / "osc",
        "path_OSL": ROOT / "osl",
    }
    configured = {
        name: path.resolve() if path.is_dir() else None
        for name, path in default_paths.items()
    }
    if not PATH_CONFIG_FILE.exists():
        return configured
    try:
        saved = json.loads(PATH_CONFIG_FILE.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise PlatformError("invalid_path_config", f"paths.json kon niet worden gelezen: {exc}.") from exc
    if not isinstance(saved, dict) or set(saved) - set(PATH_ATTRIBUTES):
        raise PlatformError("invalid_path_config", "paths.json bevat ongeldige padinstellingen.")
    for name in PATH_ATTRIBUTES:
        if name not in saved:
            continue
        value = saved.get(name)
        if value is None:
            configured[name] = None
            continue
        if not isinstance(value, str) or not value or "\x00" in value:
            raise PlatformError("invalid_path_config", f"paths.json bevat een ongeldig pad voor {name}.")
        path = Path(value).expanduser()
        if not path.is_absolute():
            path = ROOT / path
        try:
            configured[name] = path.resolve(strict=False)
        except (OSError, RuntimeError) as exc:
            raise PlatformError("invalid_path_config", f"Pad voor {name} is ongeldig: {exc}.") from exc
    return configured


def ensure_platform_directory(path: Path, label: str) -> None:
    """Create a platform-owned directory while rejecting symlinks in its path."""
    root = ROOT.resolve()
    absolute = path.absolute()
    if not absolute.is_relative_to(root):
        raise PlatformError("unsafe_internal_path", f"{label} moet binnen het platform blijven.")
    current = root
    try:
        for component in absolute.relative_to(root).parts:
            current = current / component
            if current.is_symlink():
                raise PlatformError("unsafe_internal_path", f"{label} mag geen symbolische koppeling bevatten: {current}.")
            current.mkdir(exist_ok=True)
            if not current.resolve().is_relative_to(root):
                raise PlatformError("unsafe_internal_path", f"{label} wijst buiten het platform.")
    except OSError as exc:
        raise PlatformError("unsafe_internal_path", f"{label} kon niet veilig worden aangemaakt: {exc}.") from exc


def find_osl_archive(name: str, directory: Path) -> Path:
    archive = directory / f"{name}.osl"
    if not archive.is_file():
        raise PlatformError("unknown_library", f"OSL-bestand niet gevonden in {directory}: {name}.osl.")
    if archive.is_symlink() or not archive.resolve().is_relative_to(directory.resolve()):
        raise PlatformError("invalid_archive", f"OSL-archieven moeten gewone bestanden binnen {directory} zijn: {name}.osl.")
    return archive


def json_load(path: Path, label: str) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise PlatformError("invalid_osl", f"{label} ontbreekt of bevat ongeldige JSON: {exc}.") from exc
    if not isinstance(value, dict):
        raise PlatformError("invalid_osl", f"{label} moet een JSON-object zijn.")
    return value


# OSL manifest validation, archive extraction, and installation staging
def validate_osl(root: Path, expected_library: str | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    root_resolved = root.resolve()
    manifest_path = root / "manifest.json"
    help_path = root / "help.json"
    if (not manifest_path.is_file() or not help_path.is_file()
            or not manifest_path.resolve().is_relative_to(root_resolved)
            or not help_path.resolve().is_relative_to(root_resolved)):
        raise PlatformError("invalid_osl", "manifest.json en help.json moeten direct in de hoofdmap van het OSL-archief staan.")
    manifest = json_load(manifest_path, "manifest.json")
    help_menu = json_load(help_path, "help.json")
    protocol = manifest.get("protocol")
    if protocol != PTP_PROTOCOL_VERSION:
        if protocol is None:
            raise PlatformError("v2_manifest", "Dit OSL gebruikt geen ProjectXodeon v3-protocol. Automatische v2-migratie is niet beschikbaar.")
        raise PlatformError("protocol_mismatch", f"OSL gebruikt protocol v{protocol}; ProjectXodeon v{PTP_PROTOCOL_VERSION} is vereist.")
    library = manifest.get("library")
    version = manifest.get("version")
    runtime = manifest.get("runtime")
    commands = manifest.get("commands")
    if not isinstance(library, str) or not LIBRARY_RE.fullmatch(library):
        raise PlatformError("invalid_osl", "manifest.json: library moet een kleine-letter librarynaam zijn.")
    if expected_library is not None and library != expected_library:
        raise PlatformError("invalid_osl", f"Bestandsnaam is {expected_library!r}, maar het manifest noemt {library!r}.")
    if (not isinstance(version, str) or not re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z._+-]{0,63}", version)
            or ".." in version):
        raise PlatformError("invalid_osl", "manifest.json: version moet een veilige versie/mapnaam zijn.")
    if not isinstance(runtime, str) or not runtime:
        raise PlatformError("invalid_osl", "manifest.json: runtime moet een relatief pad naar de runtime bevatten.")
    capabilities = manifest.get("capabilities")
    if (not isinstance(capabilities, list) or not capabilities
            or any(not isinstance(item, str) or item not in KNOWN_CAPABILITIES for item in capabilities)
            or len(set(capabilities)) != len(capabilities)):
        raise PlatformError("invalid_capabilities", "manifest.json: capabilities moet een niet-lege lijst met bekende, unieke waarden zijn.")
    dependencies = manifest.get("dependencies", [])
    if not isinstance(dependencies, list) or any(
            not isinstance(item, str) or not re.fullmatch(r"[a-z][a-z0-9_-]*@[0-9A-Za-z][0-9A-Za-z._+-]{0,63}", item)
            or ".." in item for item in dependencies):
        raise PlatformError("invalid_dependencies", "manifest.json: dependencies moet een lijst met library@version-waarden zijn.")
    if len(set(dependencies)) != len(dependencies):
        raise PlatformError("invalid_dependencies", "manifest.json: dependencies mag geen dubbele waarden bevatten.")
    runtime_path = safe_archive_path(runtime)
    if not isinstance(commands, dict) or not commands:
        raise PlatformError("invalid_osl", "manifest.json: commands moet minstens één commando bevatten.")
    entrypoint = manifest.get("entrypoint")
    if entrypoint is not None:
        if not isinstance(entrypoint, str) or not entrypoint:
            raise PlatformError("invalid_osl", "manifest.json: entrypoint moet een relatief pad zijn.")
        safe_archive_path(entrypoint)
    for command, spec in commands.items():
        if not isinstance(command, str) or not COMMAND_RE.fullmatch(command) or not isinstance(spec, dict):
            raise PlatformError("invalid_osl", f"Ongeldige command-definitie in manifest: {command!r}.")
        _validate_argument_specs(spec.get("arguments"), f"manifest.json, commando {command}")
    runtime_file = root.joinpath(*runtime_path.parts)
    if not runtime_file.is_file() or not runtime_file.resolve().is_relative_to(root_resolved):
        raise PlatformError("invalid_osl", f"Runtimebestand ontbreekt: {runtime}.")
    if entrypoint:
        entrypoint_file = root.joinpath(*safe_archive_path(entrypoint).parts)
        if not entrypoint_file.is_file() or not entrypoint_file.resolve().is_relative_to(root_resolved):
            raise PlatformError("invalid_osl", f"Entrypointbestand ontbreekt: {entrypoint}.")

    if help_menu.get("library") != library or help_menu.get("version") != version:
        raise PlatformError("invalid_osl", "library en version in help.json moeten overeenkomen met manifest.json.")
    help_commands = help_menu.get("commands")
    if not isinstance(help_commands, dict) or set(help_commands) != set(commands):
        raise PlatformError("invalid_osl", "De commandolijst in help.json komt niet overeen met manifest.json.")
    for command, spec in commands.items():
        help_spec = help_commands.get(command)
        if not isinstance(help_spec, dict) or not isinstance(help_spec.get("description"), str):
            raise PlatformError("invalid_osl", f"help.json mist een beschrijving voor {command}.")
        _validate_argument_specs(help_spec.get("arguments"), f"help.json, commando {command}")
        if _argument_signature(spec["arguments"]) != _argument_signature(help_spec["arguments"]):
            raise PlatformError("invalid_osl", f"Argumenten in help.json en manifest.json verschillen voor {command}.")
    return manifest, help_menu


def _validate_argument_specs(arguments: Any, label: str) -> None:
    if not isinstance(arguments, dict):
        raise PlatformError("invalid_osl", f"{label}: arguments moet een JSON-object zijn.")
    for name, spec in arguments.items():
        if not isinstance(name, str) or not ARGUMENT_RE.fullmatch(name) or not isinstance(spec, dict):
            raise PlatformError("invalid_osl", f"{label}: ongeldige argumentdefinitie {name!r}.")
        if spec.get("type") not in SUPPORTED_TYPES or not isinstance(spec.get("required"), bool):
            raise PlatformError("invalid_osl", f"{label}: argument {name} moet type en boolean required bevatten.")


def _argument_signature(arguments: dict[str, Any]) -> dict[str, tuple[str, bool]]:
    return {name: (spec["type"], spec["required"]) for name, spec in arguments.items()}


def unpack_osl_archive(archive: Path, stage: Path, expected_library: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """Safely extract and fully validate one OSL ZIP into a fresh staging directory."""
    stage_parent = stage.parent.resolve(strict=False)
    allowed_stages = (PERMANENT_DIR.resolve(strict=False), TEMP_DIR.resolve(strict=False))
    if not any(stage_parent.is_relative_to(allowed) for allowed in allowed_stages):
        raise PlatformError("invalid_archive", "OSL stagingmap moet binnen intern/osl-roots/ of intern/temp-osl/ staan.")
    if stage.parent.is_symlink():
        raise PlatformError("invalid_archive", "OSL stagingmap mag geen symbolische koppeling zijn.")
    stage.mkdir(parents=True, exist_ok=False)
    try:
        if archive.stat().st_size > MAX_ARCHIVE_BYTES:
            raise PlatformError("invalid_archive", "Het OSL-archiefbestand is groter dan 100 MB.")
        with zipfile.ZipFile(archive, "r") as zf:
            entries = zf.infolist()
            if len(entries) > MAX_ARCHIVE_FILES:
                raise PlatformError("invalid_archive", "Het OSL-archief bevat te veel bestanden.")
            if sum(item.file_size for item in entries) > MAX_ARCHIVE_BYTES:
                raise PlatformError("invalid_archive", "Het uitgepakte OSL-archief is groter dan 100 MB.")
            seen: dict[str, bool] = {}
            checked: list[tuple[zipfile.ZipInfo, PurePosixPath, bool]] = []
            for item in entries:
                is_dir = item.is_dir() or item.filename.endswith(("/", "\\"))
                raw_name = item.filename.rstrip("/\\") if is_dir else item.filename
                safe = safe_archive_path(raw_name)
                normalized = safe.as_posix()
                folded = normalized.casefold()
                if folded in seen:
                    raise PlatformError("invalid_archive", f"Dubbel of conflicterend pad in OSL-archief: {normalized}.")
                seen[folded] = is_dir
                if item.flag_bits & 0x1:
                    raise PlatformError("invalid_archive", f"Versleutelde bestanden zijn niet toegestaan: {normalized}.")
                mode = (item.external_attr >> 16) & 0xFFFF
                kind = mode & 0o170000
                if kind == 0o120000:
                    raise PlatformError("invalid_archive", f"Symbolische links zijn niet toegestaan: {normalized}.")
                if kind not in (0, 0o100000, 0o040000):
                    raise PlatformError("invalid_archive", f"Speciaal bestandstype is niet toegestaan: {normalized}.")
                if is_dir and kind == 0o100000:
                    raise PlatformError("invalid_archive", f"Bestand/map-conflict in OSL-archief: {normalized}.")
                if not is_dir and kind == 0o040000:
                    raise PlatformError("invalid_archive", f"Bestand/map-conflict in OSL-archief: {normalized}.")
                checked.append((item, safe, is_dir))
            files = {path.as_posix().casefold() for _, path, is_dir in checked if not is_dir}
            for _, path, _ in checked:
                for parent in path.parents:
                    if parent.as_posix() != "." and parent.as_posix().casefold() in files:
                        raise PlatformError("invalid_archive", f"Een bestand wordt ook als map gebruikt: {parent.as_posix()}.")
            stage_resolved = stage.resolve()
            for item, safe, is_dir in checked:
                target = stage.joinpath(*safe.parts)
                if not target.resolve(strict=False).is_relative_to(stage_resolved):
                    raise PlatformError("invalid_archive", f"Archiefpad komt buiten de stagingmap: {item.filename!r}.")
                if is_dir:
                    target.mkdir(parents=True, exist_ok=True)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(item, "r") as source, target.open("wb") as dest:
                        shutil.copyfileobj(source, dest)
        return validate_osl(stage, expected_library)
    except zipfile.BadZipFile as exc:
        raise PlatformError("invalid_archive", f"{archive} is geen geldig ZIP/OSL-archief.") from exc
    except (OSError, RuntimeError, zipfile.LargeZipFile, zlib.error, EOFError, NotImplementedError) as exc:
        raise PlatformError("invalid_archive", f"OSL-archief kon niet worden gevalideerd: {exc}.") from exc


def commit_osl_stage(stage: Path, final_root: Path) -> None:
    """Atomically commit validated OSL data, retrying transient Windows locks."""
    for attempt in range(len(OSL_STAGE_RENAME_RETRY_DELAYS) + 1):
        try:
            stage.rename(final_root)
            return
        except PermissionError as exc:
            if getattr(exc, "winerror", None) not in (5, 32, 33) or attempt >= len(OSL_STAGE_RENAME_RETRY_DELAYS):
                raise
            time.sleep(OSL_STAGE_RENAME_RETRY_DELAYS[attempt])


def parse_invocation(line: str) -> tuple[str, str, dict[str, str]]:
    """Parse library.command name[value] tokens; quoted values may contain a closing bracket."""
    text = line.strip()
    match = re.match(r"([a-z][a-z0-9_-]*\.[a-z][a-z0-9_.]*)", text)
    if not match:
        raise PlatformError("malformed_command", "Verwacht: library.command argument[waarde].")
    target = match.group(1)
    if not COMMAND_RE.fullmatch(target.split(".", 1)[1]):
        raise PlatformError("malformed_command", "De commandonaam is ongeldig; gebruik kleine letters.")
    library, command = target.split(".", 1)
    pos = match.end()
    arguments: dict[str, str] = {}
    while pos < len(text):
        while pos < len(text) and text[pos].isspace():
            pos += 1
        if pos == len(text):
            break
        name_match = re.match(r"([a-z][a-z0-9_]*)\[", text[pos:])
        if not name_match:
            raise PlatformError("malformed_argument", f"Verkeerd argument vanaf: {text[pos:pos + 24]!r}.")
        name = name_match.group(1)
        if name in arguments:
            raise PlatformError("duplicate_argument", f"Argument {name!r} is dubbel opgegeven.")
        pos += name_match.end()
        value_chars: list[str] = []
        if pos < len(text) and text[pos] == '"':
            pos += 1
            closed_quote = False
            while pos < len(text):
                char = text[pos]
                if char == "\\":
                    pos += 1
                    if pos >= len(text):
                        break
                    escaped = text[pos]
                    value_chars.append({"n": "\n", "r": "\r", "t": "\t"}.get(escaped, escaped))
                    pos += 1
                elif char == '"':
                    pos += 1
                    closed_quote = True
                    break
                else:
                    value_chars.append(char)
                    pos += 1
            if not closed_quote or pos >= len(text) or text[pos] != "]":
                raise PlatformError("malformed_argument", f"Argument {name!r} heeft geen geldige afsluitende quote en haak.")
            pos += 1
        else:
            while pos < len(text) and text[pos] != "]":
                if text[pos] == "[":
                    raise PlatformError("malformed_argument", f"Geneste haken zijn niet toegestaan in argument {name!r}.")
                value_chars.append(text[pos])
                pos += 1
            if pos >= len(text):
                raise PlatformError("malformed_argument", f"Argument {name!r} mist een sluitende ].")
            pos += 1
        if pos < len(text) and not text[pos].isspace():
            raise PlatformError("malformed_argument", "Argumenten moeten door een spatie worden gescheiden.")
        arguments[name] = "".join(value_chars)
    return library, command, arguments


def coerce_arguments(raw: dict[str, str], schema: dict[str, Any]) -> dict[str, Any]:
    for name in raw:
        if name not in schema:
            raise PlatformError("unknown_argument", f"Onbekend argument: {name}.")
    converted: dict[str, Any] = {}
    for name, spec in schema.items():
        if name not in raw:
            if spec["required"]:
                raise PlatformError("missing_argument", f"Verplicht argument ontbreekt: {name}.")
            continue
        value = raw[name]
        kind = spec["type"]
        try:
            if kind == "string":
                converted[name] = value
            elif kind == "integer":
                if not re.fullmatch(r"[+-]?\d+", value.strip()):
                    raise ValueError
                converted[name] = int(value.strip(), 10)
            elif kind == "number":
                converted[name] = float(value)
                if not math.isfinite(converted[name]):
                    raise ValueError
            elif kind == "boolean":
                if value.lower() not in ("true", "false"):
                    raise ValueError
                converted[name] = value.lower() == "true"
        except (ValueError, OverflowError):
            raise PlatformError("wrong_argument_type", f"Argument {name!r} moet van type {kind} zijn.") from None
    return converted


# Child process lifecycle
class WindowsJob:
    """Windows Job Object, so a timed-out OSL and its child processes are terminated together."""
    def __init__(self, process: subprocess.Popen[str]):
        self.handle = None
        if os.name != "nt":
            return
        import ctypes
        from ctypes import wintypes

        class IO_COUNTERS(ctypes.Structure):
            _fields_ = [(field, ctypes.c_ulonglong) for field in (
                "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]

        class BASIC_LIMIT(ctypes.Structure):
            _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong),
                        ("PerJobUserTimeLimit", ctypes.c_longlong),
                        ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                        ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                        ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                        ("SchedulingClass", wintypes.DWORD)]

        class EXTENDED_LIMIT(ctypes.Structure):
            _fields_ = [("BasicLimitInformation", BASIC_LIMIT), ("IoInfo", IO_COUNTERS),
                        ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                        ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateJobObjectW.restype = wintypes.HANDLE
        handle = kernel32.CreateJobObjectW(None, None)
        if not handle:
            raise OSError(ctypes.get_last_error(), "CreateJobObjectW mislukt")
        info = EXTENDED_LIMIT()
        info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not kernel32.SetInformationJobObject(handle, 9, ctypes.byref(info), ctypes.sizeof(info)):
            error = ctypes.get_last_error()
            kernel32.CloseHandle(handle)
            raise OSError(error, "SetInformationJobObject mislukt")
        if not kernel32.AssignProcessToJobObject(handle, wintypes.HANDLE(process._handle)):
            error = ctypes.get_last_error()
            kernel32.CloseHandle(handle)
            raise OSError(error, "AssignProcessToJobObject mislukt")
        self.handle = handle
        self._kernel32 = kernel32

    def terminate(self) -> None:
        if self.handle:
            self._kernel32.TerminateJobObject(self.handle, 1)

    def close(self) -> None:
        if self.handle:
            self._kernel32.CloseHandle(self.handle)
            self.handle = None


class Terminal:
    """One interactive session with its loaded libraries and local process state."""

    def __init__(self) -> None:
        configured_paths = load_configured_paths()
        self.osl_directory = configured_paths["path_OSL"]
        self.osc_directory = configured_paths["path_OSC"]
        self.filesystem_root = configured_paths["path_filesystem"]
        ensure_platform_directory(PERMANENT_DIR, "intern/osl-roots/")
        ensure_platform_directory(TEMP_DIR, "intern/temp-osl/")
        self.startup_warnings: list[str] = []
        with self._registry_lock():
            self.startup_warnings.extend(self._recover_transaction_artifacts())
            self.session_id = uuid.uuid4().hex
            self.session_dir = TEMP_DIR / self.session_id
            try:
                self.session_dir.mkdir(parents=True, exist_ok=False)
                (self.session_dir / ".owner").write_text(f"{os.getpid()}\n", encoding="ascii")
            except OSError as exc:
                shutil.rmtree(self.session_dir, ignore_errors=True)
                raise PlatformError("temp_directory_error", f"De tijdelijke OSL-map kon niet worden voorbereid: {exc}.") from exc
        self.libraries: dict[str, dict[str, Any]] = {}
        self.installed_versions: dict[str, str] = {}
        self.registry: dict[str, Any] = {"schema_version": REGISTRY_SCHEMA_VERSION, "libraries": {}}
        self._load_permanent_libraries()

    def _require_path(self, name: str) -> Path:
        path = getattr(self, PATH_ATTRIBUTES[name])
        if path is None:
            raise PlatformError(
                "path_not_configured",
                f"{name} has not been configured. Set it with: path {name} path[\"...\"]",
            )
        if not path.is_dir():
            raise PlatformError(
                "configured_path_missing",
                f"{name} is configured as {path}, but that folder does not exist or is unavailable.",
            )
        return path.resolve()

    def _save_paths(self) -> None:
        payload = {
            name: str(path) if path is not None else None
            for name, attribute in PATH_ATTRIBUTES.items()
            for path in (getattr(self, attribute),)
        }
        temporary = PATH_CONFIG_FILE.with_name(PATH_CONFIG_FILE.name + ".tmp-" + uuid.uuid4().hex)
        try:
            with temporary.open("x", encoding="utf-8", newline="\n") as stream:
                json.dump(payload, stream, ensure_ascii=False, indent=2, sort_keys=True)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, PATH_CONFIG_FILE)
        except OSError as exc:
            raise PlatformError("path_config_write_failed", f"Padinstellingen konden niet worden opgeslagen: {exc}.") from exc
        finally:
            temporary.unlink(missing_ok=True)

    # Startup recovery and registry persistence
    @staticmethod
    def _recover_transaction_artifacts() -> list[str]:
        """Recover interrupted removals and clean ProjectXodeon-managed staging artifacts."""
        warnings: list[str] = []
        for path in TEMP_DIR.iterdir():
            if path.name.startswith(".r-"):
                if path.is_symlink() or not path.is_dir():
                    path.unlink(missing_ok=True)
                    continue
                marker = path / "transaction.json"
                payload = path / "payload"
                if marker.is_symlink() or not marker.is_file():
                    if not payload.exists():
                        shutil.rmtree(path, ignore_errors=True)
                    else:
                        warnings.append(f"Removal recovery metadata is missing: {path.name}.")
                    continue
                try:
                    transaction = json_load(marker, "removal transaction")
                    name = transaction.get("library")
                    version = transaction.get("version")
                    if (not isinstance(name, str) or not LIBRARY_RE.fullmatch(name)
                            or not isinstance(version, str)
                            or not re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z._+-]{0,63}", version)
                            or ".." in version):
                        raise PlatformError("invalid_transaction", "Removal transaction fields are invalid.")
                    current = Terminal._read_registry_snapshot()
                    entry = current["libraries"].get(name)
                    still_registered = entry is not None and version in entry["versions"]
                    original = PERMANENT_DIR / name / version
                    if still_registered:
                        if payload.exists() and not original.exists():
                            ensure_platform_directory(original.parent, "Plugin recovery path")
                            commit_osl_stage(payload, original)
                        if original.is_dir() and not original.is_symlink():
                            shutil.rmtree(path, ignore_errors=True)
                        else:
                            warnings.append(f"Installed plugin recovery needs attention: {name} v{version}.")
                    else:
                        shutil.rmtree(path, ignore_errors=True)
                except (PlatformError, OSError) as exc:
                    warnings.append(f"Removal recovery needs attention for {path.name}: {exc}.")
            elif path.name.startswith((".s-", ".p-")) and not Terminal._stage_owner_alive(path.name):
                if path.is_dir() and not path.is_symlink():
                    shutil.rmtree(path, ignore_errors=True)
                else:
                    path.unlink(missing_ok=True)
            elif re.fullmatch(r"[0-9a-f]{32}", path.name):
                if path.is_symlink() or not path.is_dir():
                    path.unlink(missing_ok=True)
                    continue
                owner_file = path / ".owner"
                if not owner_file.exists():
                    shutil.rmtree(path, ignore_errors=True)
                    continue
                if owner_file.is_symlink():
                    continue
                try:
                    owner_pid = int(owner_file.read_text(encoding="ascii").strip())
                except (OSError, UnicodeError, ValueError):
                    continue
                if owner_pid > 0 and not Terminal._process_is_alive(owner_pid):
                    shutil.rmtree(path, ignore_errors=True)
        for path in INTERNAL_DIR.glob("installed-osls.json.tmp-*"):
            if path.is_file() and not path.is_symlink():
                path.unlink(missing_ok=True)
        return warnings

    @staticmethod
    def _stage_owner_alive(name: str) -> bool:
        match = re.fullmatch(r"\.[sp]-(\d+)-[0-9a-f]{32}", name)
        if not match:
            return False
        return Terminal._process_is_alive(int(match.group(1)))

    @staticmethod
    def _process_is_alive(pid: int) -> bool:
        try:
            os.kill(pid, 0)
            return True
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        except OSError:
            return False

    def _load_permanent_libraries(self) -> None:
        if not REGISTRY_FILE.exists():
            return
        try:
            registry = json_load(REGISTRY_FILE, "installed-osls.json")
            values = registry.get("libraries")
            if registry.get("schema_version") != REGISTRY_SCHEMA_VERSION or not isinstance(values, dict):
                raise PlatformError("v2_registry", "Dit register gebruikt geen ProjectXodeon v3-formaat. Automatische v2-migratie is niet beschikbaar.")
            self.registry = registry
            for name, entry in sorted(values.items()):
                if not isinstance(name, str) or not LIBRARY_RE.fullmatch(name) or not isinstance(entry, dict):
                    raise PlatformError("invalid_registry", "installed-osls.json bevat een ongeldige library.")
                active = entry.get("active")
                versions = entry.get("versions")
                enabled = entry.get("enabled")
                if not isinstance(active, str) or not isinstance(enabled, bool) or not isinstance(versions, dict):
                    raise PlatformError("invalid_registry", f"Registry-entry voor {name!r} is ongeldig.")
                for version in versions:
                    if not isinstance(version, str) or not re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z._+-]{0,63}", version) or ".." in version:
                        raise PlatformError("invalid_registry", f"Ongeldige versie voor {name!r}.")
                if not enabled:
                    continue
                version_dir = PERMANENT_DIR / name / active
                if version_dir.is_symlink() or not version_dir.is_dir() or not version_dir.resolve().is_relative_to(PERMANENT_DIR.resolve()):
                    raise PlatformError("invalid_osl", f"Actieve OSL-map ontbreekt: {name} v{active}.")
                manifest, help_menu = validate_osl(version_dir, name)
                if manifest["version"] != active:
                    raise PlatformError("invalid_osl", f"Actieve versie komt niet overeen voor {name}.")
                self.libraries[name] = {"root": version_dir, "manifest": manifest, "help": help_menu, "permanent": True}
                self.installed_versions[name] = active
        except PlatformError as exc:
            self.startup_warnings.append(f"Permanente OSL-registratie kon niet worden gelezen: {exc.message}")

    @staticmethod
    def _write_registry(registry: dict[str, Any]) -> None:
        temporary = REGISTRY_FILE.with_name(REGISTRY_FILE.name + ".tmp-" + uuid.uuid4().hex)
        payload = {"schema_version": REGISTRY_SCHEMA_VERSION, "libraries": registry["libraries"]}
        try:
            with temporary.open("x", encoding="utf-8", newline="\n") as stream:
                json.dump(payload, stream, ensure_ascii=False, indent=2, sort_keys=True)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, REGISTRY_FILE)
        finally:
            try:
                temporary.unlink()
            except FileNotFoundError:
                pass

    @staticmethod
    def _read_registry_snapshot() -> dict[str, Any]:
        if not REGISTRY_FILE.exists():
            return {"schema_version": REGISTRY_SCHEMA_VERSION, "libraries": {}}
        registry = json_load(REGISTRY_FILE, "installed-osls.json")
        libraries = registry.get("libraries")
        if registry.get("schema_version") != REGISTRY_SCHEMA_VERSION or not isinstance(libraries, dict):
            raise PlatformError("invalid_registry", "installed-osls.json heeft geen geldige ProjectXodeon v3-structuur.")
        for name, entry in libraries.items():
            if not isinstance(name, str) or not LIBRARY_RE.fullmatch(name) or not isinstance(entry, dict):
                raise PlatformError("invalid_registry", "installed-osls.json bevat een ongeldige library.")
            active = entry.get("active")
            enabled = entry.get("enabled")
            versions = entry.get("versions")
            if not isinstance(active, str) or not isinstance(enabled, bool) or not isinstance(versions, dict):
                raise PlatformError("invalid_registry", f"Registry-entry voor {name!r} is ongeldig.")
            if enabled and active not in versions:
                raise PlatformError("invalid_registry", f"Actieve versie ontbreekt in de registry voor {name!r}.")
            for version, metadata in versions.items():
                if (not isinstance(version, str)
                        or not re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z._+-]{0,63}", version)
                        or ".." in version or not isinstance(metadata, dict)):
                    raise PlatformError("invalid_registry", f"Ongeldige versie voor {name!r}.")
                capabilities = metadata.get("capabilities")
                if (metadata.get("protocol") != PTP_PROTOCOL_VERSION
                        or not isinstance(metadata.get("manifest_sha256"), str)
                        or not re.fullmatch(r"[0-9a-f]{64}", metadata["manifest_sha256"])
                        or not isinstance(capabilities, list)
                        or any(not isinstance(capability, str) or capability not in KNOWN_CAPABILITIES
                               for capability in capabilities)
                        or len(capabilities) != len(set(capabilities))
                        or metadata.get("status") != "installed"):
                    raise PlatformError("invalid_registry", f"Metadata voor {name!r} v{version} is ongeldig.")
        return registry

    @contextmanager
    def _registry_lock(self):
        started = time.monotonic()
        while True:
            try:
                with REGISTRY_LOCK_FILE.open("x", encoding="utf-8") as stream:
                    stream.write(json.dumps({"pid": os.getpid(), "time": time.time()}))
                break
            except FileExistsError:
                try:
                    if time.time() - REGISTRY_LOCK_FILE.stat().st_mtime > 60:
                        REGISTRY_LOCK_FILE.unlink(missing_ok=True)
                        continue
                except OSError:
                    pass
                if time.monotonic() - started > 15:
                    raise PlatformError("registry_locked", "Het ProjectXodeon-register blijft vergrendeld.")
                time.sleep(0.05)
        try:
            yield
        finally:
            REGISTRY_LOCK_FILE.unlink(missing_ok=True)

    # Temporary and permanent OSL imports
    def import_osl(self, name: str) -> str:
        if not LIBRARY_RE.fullmatch(name):
            raise PlatformError("invalid_library_name", "Librarynamen moeten uit kleine letters bestaan.")
        if name in self.libraries:
            raise PlatformError("duplicate_library", f"Library {name!r} is al geladen.")
        archive = find_osl_archive(name, self._require_path("path_OSL"))
        stage_parent = self.session_dir / name
        # Keep the staging path short.  A deep package path is common on Windows
        # (for example in a synced or managed workspace) and can otherwise hit
        # MAX_PATH before the archive is even validated.
        stage = TEMP_DIR / f".s-{os.getpid()}-{uuid.uuid4().hex}"
        try:
            stage_parent.mkdir(parents=True, exist_ok=True)
            manifest, help_menu = unpack_osl_archive(archive, stage, name)
            version = manifest["version"]
            final_root = stage_parent / version
            if final_root.exists():
                raise PlatformError("invalid_osl", f"Versie {version!r} staat al in de tijdelijke sessiemap.")
            commit_osl_stage(stage, final_root)
            self.libraries[name] = {"root": final_root, "manifest": manifest, "help": help_menu, "permanent": False}
            return f"Library {name} v{version} tijdelijk geïmporteerd."
        except PlatformError:
            raise
        except OSError as exc:
            raise PlatformError("invalid_osl", f"OSL import mislukt: {exc}.") from exc
        finally:
            if stage.exists():
                shutil.rmtree(stage, ignore_errors=True)
            try:
                stage_parent.rmdir()
            except OSError:
                pass

    def pimport_osl(self, name: str) -> str:
        if not LIBRARY_RE.fullmatch(name):
            raise PlatformError("invalid_library_name", "Librarynamen moeten uit kleine letters bestaan.")
        archive = find_osl_archive(name, self._require_path("path_OSL"))
        stage_parent = PERMANENT_DIR / name
        # See import_osl: keep temporary extraction independent from the
        # package/session path so portable installs also work under long paths.
        stage = TEMP_DIR / f".s-{os.getpid()}-{uuid.uuid4().hex}"
        final_root: Path | None = None
        try:
            stage_parent.mkdir(parents=True, exist_ok=True)
            manifest, help_menu = unpack_osl_archive(archive, stage, name)
            version = manifest["version"]
            if name in self.libraries and self.libraries[name]["manifest"]["version"] == version:
                existing = self.libraries[name]["manifest"]["version"]
                code = "duplicate_library" if existing == version else "library_version_conflict"
                raise PlatformError(code, f"Library {name!r} v{existing} is al geladen; v{version} wordt niet geïnstalleerd.")
            final_root = stage_parent / version
            if final_root.exists():
                raise PlatformError("duplicate_library_version", f"Library {name!r} v{version} is al geïnstalleerd.")
            probe_command, probe_spec = next(
                ((command, spec) for command, spec in manifest["commands"].items()
                 if not any(argument["required"] for argument in spec["arguments"].values())),
                next(iter(manifest["commands"].items())),
            )
            probe_arguments: dict[str, Any] = {}
            for argument, specification in probe_spec["arguments"].items():
                if not specification["required"]:
                    continue
                kind = specification["type"]
                probe_arguments[argument] = {
                    "string": "pimport-probe",
                    "integer": 1,
                    "number": 1.0,
                    "boolean": False,
                }[kind]
            probe_filesystem = TEMP_DIR / f".p-{os.getpid()}-{uuid.uuid4().hex}"
            probe_filesystem.mkdir()
            try:
                probe_result = self.invoke(
                    {"root": stage, "manifest": manifest}, probe_command, probe_arguments,
                    filesystem_root=probe_filesystem, require_success=True,
                )
            finally:
                shutil.rmtree(probe_filesystem, ignore_errors=True)
            with self._registry_lock():
                new_registry = self._read_registry_snapshot()
                existing_entry = new_registry["libraries"].get(name)
                if existing_entry is not None and version in existing_entry["versions"]:
                    raise PlatformError("duplicate_library_version", f"Library {name!r} v{version} is al geïnstalleerd.")
                if final_root.exists():
                    raise PlatformError("duplicate_library_version", f"Library {name!r} v{version} is al geïnstalleerd.")
                commit_osl_stage(stage, final_root)
                entry = new_registry["libraries"].setdefault(name, {"versions": {}, "active": version, "enabled": True})
                entry.setdefault("versions", {})[version] = {
                    "manifest_sha256": hashlib.sha256((final_root / "manifest.json").read_bytes()).hexdigest(),
                    "protocol": manifest["protocol"],
                    "capabilities": list(manifest["capabilities"]),
                    "status": "installed",
                }
                entry["active"] = version
                entry["enabled"] = True
                try:
                    self._write_registry(new_registry)
                except OSError as exc:
                    shutil.rmtree(final_root, ignore_errors=True)
                    raise PlatformError("registration_failed", f"OSL-installatie is teruggedraaid omdat registratie mislukte: {exc}.") from exc
                self.registry = new_registry
                self.installed_versions[name] = version
            self.libraries[name] = {"root": final_root, "manifest": manifest, "help": help_menu, "permanent": True}
            return f"Library {name} v{version} permanent geïmporteerd; pimport-probe {name}.{probe_command}: {probe_result!r}."
        except PlatformError:
            raise
        except OSError as exc:
            if final_root is not None and final_root.exists() and not self.registry.get("libraries", {}).get(name, {}).get("versions", {}).get(final_root.name):
                shutil.rmtree(final_root, ignore_errors=True)
            raise PlatformError("invalid_osl", f"Permanente OSL-import mislukt: {exc}.") from exc
        finally:
            if stage.exists():
                shutil.rmtree(stage, ignore_errors=True)
            try:
                stage_parent.rmdir()
            except OSError:
                pass

    # Plugin lifecycle
    def _activate_plugin(self, name: str, version: str | None) -> str:
        with self._registry_lock():
            updated = self._read_registry_snapshot()
            entry = updated["libraries"].get(name)
            if entry is None:
                raise PlatformError("unknown_plugin", f"Plugin {name!r} is niet geïnstalleerd.")
            if version is None:
                versions = sorted(entry["versions"])
                if not versions:
                    raise PlatformError("unknown_plugin", f"Plugin {name!r} heeft geen versies.")
                version = versions[-1]
            if version not in entry["versions"]:
                raise PlatformError("unknown_plugin_version", f"Plugin {name!r} v{version} is niet geïnstalleerd.")
            version_dir = PERMANENT_DIR / name / version
            if (version_dir.is_symlink() or not version_dir.is_dir()
                    or not version_dir.resolve().is_relative_to(PERMANENT_DIR.resolve())):
                raise PlatformError("invalid_osl", f"Pluginmap ontbreekt of is onveilig: {name} v{version}.")
            manifest, help_menu = validate_osl(version_dir, name)
            entry["active"] = version
            entry["enabled"] = True
            try:
                self._write_registry(updated)
            except OSError as exc:
                raise PlatformError("registration_failed", f"Activering is niet vastgelegd: {exc}.") from exc
            self.registry = updated
            self.installed_versions[name] = version
            self.libraries[name] = {"root": version_dir, "manifest": manifest, "help": help_menu, "permanent": True}
        return f"Plugin {name} v{version} ingeschakeld."

    def _disable_plugin(self, name: str) -> str:
        with self._registry_lock():
            updated = self._read_registry_snapshot()
            entry = updated["libraries"].get(name)
            if entry is None:
                raise PlatformError("unknown_plugin", f"Plugin {name!r} is niet geïnstalleerd.")
            entry["enabled"] = False
            try:
                self._write_registry(updated)
            except OSError as exc:
                raise PlatformError("registration_failed", f"Uitschakelen is niet vastgelegd: {exc}.") from exc
            self.registry = updated
            self.installed_versions.pop(name, None)
            self.libraries.pop(name, None)
        return f"Plugin {name} uitgeschakeld."

    def _remove_plugin(self, name: str, version: str) -> str:
        with self._registry_lock():
            current = self._read_registry_snapshot()
            entry = current["libraries"].get(name)
            if entry is None:
                raise PlatformError("unknown_plugin", f"Plugin {name!r} is niet geïnstalleerd.")
            if version not in entry["versions"]:
                raise PlatformError("unknown_plugin_version", f"Plugin {name!r} v{version} is niet geïnstalleerd.")
            if entry["enabled"] and entry["active"] == version:
                raise PlatformError("active_plugin", "De actieve pluginversie kan niet worden verwijderd.")

            version_dir = PERMANENT_DIR / name / version
            if (version_dir.is_symlink() or not version_dir.is_dir()
                    or not version_dir.resolve().is_relative_to(PERMANENT_DIR.resolve())):
                raise PlatformError("invalid_osl", f"Pluginmap ontbreekt of is onveilig: {name} v{version}.")

            updated = json.loads(json.dumps(current))
            updated_entry = updated["libraries"][name]
            del updated_entry["versions"][version]
            if not updated_entry["versions"]:
                del updated["libraries"][name]
            elif updated_entry["active"] == version:
                updated_entry["active"] = sorted(updated_entry["versions"])[-1]

            transaction_dir = TEMP_DIR / (".r-" + uuid.uuid4().hex)
            transaction_dir.mkdir()
            marker = transaction_dir / "transaction.json"
            payload = transaction_dir / "payload"
            try:
                with marker.open("x", encoding="utf-8", newline="\n") as stream:
                    json.dump({"library": name, "version": version}, stream, separators=(",", ":"))
                    stream.write("\n")
                    stream.flush()
                    os.fsync(stream.fileno())
                commit_osl_stage(version_dir, payload)
                try:
                    self._write_registry(updated)
                except OSError as exc:
                    try:
                        commit_osl_stage(payload, version_dir)
                    except OSError as rollback_exc:
                        raise PlatformError(
                            "remove_rollback_failed",
                            f"Registry-write failed; plugin recovery is pending: {rollback_exc}.",
                        ) from rollback_exc
                    raise PlatformError("registration_failed", f"Removal was rolled back: {exc}.") from exc
            except OSError as exc:
                if payload.exists() and not version_dir.exists():
                    try:
                        commit_osl_stage(payload, version_dir)
                    except OSError as rollback_exc:
                        raise PlatformError(
                            "remove_rollback_failed",
                            f"Removal failed; plugin recovery is pending: {rollback_exc}.",
                        ) from rollback_exc
                shutil.rmtree(transaction_dir, ignore_errors=True)
                raise PlatformError("remove_failed", f"Plugin removal failed and was rolled back: {exc}.") from exc
            except PlatformError:
                if not payload.exists():
                    shutil.rmtree(transaction_dir, ignore_errors=True)
                raise
            shutil.rmtree(transaction_dir, ignore_errors=True)
            self.registry = updated
            if self.installed_versions.get(name) == version:
                self.installed_versions.pop(name, None)
                self.libraries.pop(name, None)
        return f"Plugin {name} v{version} verwijderd."

    # Plugin command parsing and dispatch
    def plugin_command(self, line: str) -> str:
        library, command, raw_args = parse_invocation(line)
        if library != "plugin":
            raise PlatformError("unknown_command", f"Onbekend plugincommando: {library}.{command}.")
        schemas = {
            "list": {},
            "inspect": {"name": {"type": "string", "required": True}},
            "enable": {"name": {"type": "string", "required": True}, "version": {"type": "string", "required": True}},
            "disable": {"name": {"type": "string", "required": True}},
            "remove": {"name": {"type": "string", "required": True}, "version": {"type": "string", "required": True}},
            "upgrade": {"name": {"type": "string", "required": True}},
        }
        if command not in schemas:
            raise PlatformError("unknown_command", f"Onbekend plugincommando: plugin.{command}.")
        arguments = coerce_arguments(raw_args, schemas[command])
        entries = self._read_registry_snapshot()["libraries"]
        if command == "list":
            if not entries:
                return "Plugins: geen"
            return "\n".join(
                f"{name} active={entry['active']} enabled={str(entry['enabled']).lower()} versions={','.join(sorted(entry['versions']))}"
                for name, entry in sorted(entries.items())
            )

        name = arguments.get("name")
        if not isinstance(name, str) or not LIBRARY_RE.fullmatch(name):
            raise PlatformError("invalid_library_name", "Pluginnamen moeten uit kleine letters bestaan.")
        if command == "inspect":
            entry = entries.get(name)
            if entry is None:
                raise PlatformError("unknown_plugin", f"Plugin {name!r} is niet geïnstalleerd.")
            return json.dumps({"name": name, **entry}, ensure_ascii=False, sort_keys=True)
        if command == "enable":
            return self._activate_plugin(name, arguments["version"])
        if command == "upgrade":
            return self._activate_plugin(name, None)
        if command == "disable":
            return self._disable_plugin(name)
        return self._remove_plugin(name, arguments["version"])

    def help_text(self, topic: str | None = None) -> str:
        if not topic:
            loaded = ", ".join(f"{name} v{lib['manifest']['version']}" for name, lib in sorted(self.libraries.items())) or "geen"
            return ("ProjectXodeon — help\n"
                    "  import <library>       tijdelijke OSL importeren\n"
                    "  pimport <library>      OSL permanent installeren\n"
                    "  oscrun <bestand>       OSC uit de ingestelde OSC-map uitvoeren\n"
                    "  path                   huidige mappen tonen\n"
                    "  path <path_name> path[\"<map>\"]  map instellen; path[] wist de instelling\n"
                    "  plugin.list           geïnstalleerde plugins tonen\n"
                    "  plugin.inspect        plugininformatie tonen\n"
                    "  plugin.enable         pluginversie inschakelen\n"
                    "  plugin.disable        plugin uitschakelen\n"
                    "  plugin.remove         inactieve pluginversie verwijderen\n"
                    "  plugin.upgrade        hoogste geïnstalleerde versie activeren\n"
                    "  help[.<library>[.<command>]]  help tonen\n"
                    "  library.command naam[waarde]  OSL-commando uitvoeren\n"
                    "  exit                    terminal afsluiten\n"
                    f"Geladen libraries: {loaded}")
        parts = topic.split(".")
        if not parts or not LIBRARY_RE.fullmatch(parts[0]):
            raise PlatformError("unknown_help", f"Ongeldig help-onderwerp: {topic}.")
        lib = self.libraries.get(parts[0])
        if not lib:
            raise PlatformError("unknown_library", f"Library {parts[0]!r} is niet geladen.")
        commands = lib["manifest"]["commands"]
        help_commands = lib["help"]["commands"]
        if len(parts) == 1:
            lines = [f"{parts[0]} v{lib['manifest']['version']} — commando's:"]
            for name in sorted(commands):
                lines.append(f"  {parts[0]}.{name}: {help_commands[name]['description']}")
            return "\n".join(lines)
        command = ".".join(parts[1:])
        if command not in commands:
            raise PlatformError("unknown_command", f"Help bestaat niet voor {parts[0]}.{command}.")
        spec = commands[command]
        desc = help_commands[command]["description"]
        args = []
        for name, arg in spec["arguments"].items():
            required = "verplicht" if arg["required"] else "optioneel"
            args.append(f"{name}[<{arg['type']}>] ({required})")
        syntax = " ".join(args)
        return f"{parts[0]}.{command} — {desc}\nGebruik: {parts[0]}.{command}" + (f" {syntax}" if syntax else "")

    def dispatch(self, line: str) -> str | None:
        stripped = line.strip()
        if not stripped:
            return None
        if stripped.lower() in ("exit", "quit"):
            return "__EXIT__"
        if stripped == "help":
            return self.help_text()
        if stripped.startswith("help."):
            return self.help_text(stripped[len("help."):])
        if stripped.startswith("help "):
            return self.help_text(stripped.split(None, 1)[1])
        if stripped.startswith("plugin."):
            return self.plugin_command(stripped)
        fields = stripped.split(None, 1)
        verb = fields[0]
        if verb == "path":
            if len(fields) == 1:
                return "\n".join(
                    f"{name}: {getattr(self, attribute) or 'not configured'}"
                    for name, attribute in PATH_ATTRIBUTES.items()
                )
            parts = fields[1].split(None, 1)
            if len(parts) != 2:
                raise PlatformError("malformed_command", 'Gebruik: path <path_name> path["<map>"].')
            path_name, argument = parts
            if path_name not in ("path_filesystem", "path_OSC", "path_OSL"):
                raise PlatformError("invalid_path_name", "Gebruik path_filesystem, path_OSC of path_OSL.")
            try:
                _library, _command, raw_arguments = parse_invocation(f"path.set {argument}")
            except PlatformError as exc:
                raise PlatformError("malformed_command", f'Gebruik: path {path_name} path["<map>"]. {exc.message}') from exc
            if set(raw_arguments) != {"path"}:
                raise PlatformError("malformed_command", 'Gebruik: path <path_name> path["<map>"].')
            configured_path = raw_arguments["path"]
            directory = None
            if configured_path:
                if "\x00" in configured_path:
                    raise PlatformError("invalid_path", "Het mappad mag geen NUL-tekens bevatten.")
                path = Path(configured_path).expanduser()
                if not path.is_absolute():
                    path = Path.cwd() / path
                directory = prepare_user_directory(path, path_name)
            attribute = PATH_ATTRIBUTES[path_name]
            previous_path = getattr(self, attribute)
            setattr(self, attribute, directory)
            try:
                self._save_paths()
            except PlatformError:
                setattr(self, attribute, previous_path)
                raise
            if directory is None:
                return f"{path_name} cleared."
            return f"{path_name} set to: {directory}"
        if verb in ("import", "pimport"):
            if len(fields) != 2 or not fields[1].strip() or len(fields[1].split()) != 1:
                raise PlatformError("malformed_command", f"Gebruik: {verb} <library>.")
            return self.import_osl(fields[1]) if verb == "import" else self.pimport_osl(fields[1])
        if verb == "oscrun":
            if len(fields) != 2 or not fields[1].strip() or len(fields[1].split()) != 1:
                raise PlatformError("malformed_command", "Gebruik: oscrun <bestand-of-pad>.")
            return self.run_osc(fields[1])
        library, command, raw_args = parse_invocation(stripped)
        loaded = self.libraries.get(library)
        if loaded is None:
            raise PlatformError("unknown_library", f"Onbekende library: {library}. Gebruik eerst: import {library}")
        commands = loaded["manifest"]["commands"]
        if command not in commands:
            raise PlatformError("unknown_command", f"Onbekend commando: {library}.{command}.")
        arguments = coerce_arguments(raw_args, commands[command]["arguments"])
        return self.invoke(loaded, command, arguments)

    # OSC path validation, planning, and execution
    def _resolve_osc_path(self, requested: str) -> Path:
        osc_directory = self._require_path("path_OSC")
        normalized = requested.replace("\\", "/")
        if (not normalized or "\x00" in normalized or normalized.startswith("/")
                or re.match(r"^[a-zA-Z]:", normalized)):
            raise PlatformError("invalid_osc_path", "oscrun accepte alleen een relatief pad binnen de ingestelde OSC-map.")
        parts = normalized.split("/")
        if parts and parts[0] == "osc":
            parts = parts[1:]
        if not parts or any(part in ("", ".", "..") for part in parts):
            raise PlatformError("invalid_osc_path", "Het OSC-pad bevat een onveilig padsegment.")
        if not parts[-1].lower().endswith(".osc"):
            parts[-1] += ".osc"
        candidate = osc_directory.joinpath(*parts).resolve(strict=False)
        if not candidate.is_relative_to(osc_directory):
            raise PlatformError("invalid_osc_path", f"Het OSC-bestand moet binnen {osc_directory} staan.")
        if not candidate.is_file():
            raise PlatformError("unknown_osc", f"OSC-bestand niet gevonden in {osc_directory}: {requested}.")
        return candidate

    def run_osc(self, requested: str) -> str:
        path = self._resolve_osc_path(requested)
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError) as exc:
            raise PlatformError("invalid_osc", f"OSC-bestand kon niet worden gelezen: {exc}.") from exc

        dependencies: dict[str, str] = {}
        source_steps: list[tuple[str, Any, Any, int]] = []
        saw_command = False
        previous_was_command = False
        error_policy = "collect"
        assertion_schemas = {
            "equals": {"value": {"type": "string", "required": True}},
            "contains": {"value": {"type": "string", "required": True}},
            "not_empty": {},
            "error": {"code": {"type": "string", "required": True}},
        }
        for line_number, source_line in enumerate(lines, 1):
            text = source_line.strip()
            if not text or text.startswith("#"):
                continue
            if text.startswith("requires"):
                if saw_command:
                    raise PlatformError("invalid_osc", f"OSC-regel {line_number}: requires-declaraties moeten vóór commando's staan.")
                match = re.fullmatch(r"requires\s+([a-z][a-z0-9_-]*)@([0-9A-Za-z][0-9A-Za-z._+-]{0,63})", text)
                if not match or ".." in match.group(2):
                    raise PlatformError("invalid_osc", f"OSC-regel {line_number}: gebruik requires <library>@<version>.")
                name, version = match.groups()
                if name in dependencies:
                    raise PlatformError("invalid_osc", f"OSC-regel {line_number}: dependency {name!r} is dubbel opgegeven.")
                dependencies[name] = version
                continue
            if text.startswith("on_error"):
                if saw_command or not re.fullmatch(r"on_error\s+(collect|stop)", text):
                    raise PlatformError("invalid_osc", f"OSC-regel {line_number}: gebruik on_error collect of on_error stop vóór taken.")
                error_policy = text.split()[1]
                continue
            if text == "join":
                source_steps.append(("join", None, None, line_number))
                previous_was_command = False
                saw_command = True
                continue
            if text.startswith("parallel "):
                match = re.fullmatch(r"parallel\s+([a-z][a-z0-9_]*)\s*=\s*(.+)", text)
                if not match:
                    raise PlatformError("invalid_osc", f"OSC-regel {line_number}: gebruik parallel task_id = library.command argument[value].")
                task_id, invocation = match.groups()
                try:
                    name, command, raw_args = parse_invocation(invocation)
                except PlatformError as exc:
                    raise PlatformError("invalid_osc", f"OSC-regel {line_number}: {exc.message}") from exc
                source_steps.append(("parallel", (task_id, name, command, raw_args), None, line_number))
                saw_command = True
                previous_was_command = False
                continue
            if text.startswith("expect "):
                match = re.fullmatch(r"expect\s+([a-z][a-z0-9_]*)\.(equals|contains|not_empty|error)(?:\s+(.+))?", text)
                if not match:
                    raise PlatformError("invalid_osc", f"OSC-regel {line_number}: gebruik expect task_id.equals value[...].")
                task_id, assertion, raw = match.groups()
                raw = raw or ""
                try:
                    arguments = coerce_arguments(parse_invocation(f"expect.{assertion} {raw}")[2], assertion_schemas[assertion])
                except PlatformError as exc:
                    raise PlatformError("invalid_osc", f"OSC-regel {line_number}: {exc.message}") from exc
                source_steps.append(("task_expect", (task_id, assertion), arguments, line_number))
                previous_was_command = False
                continue
            if text.startswith("expect."):
                if not previous_was_command:
                    raise PlatformError("invalid_osc", f"OSC-regel {line_number}: expect.* moet direct na een OSL-commando staan.")
                try:
                    library, assertion, raw_args = parse_invocation(text)
                except PlatformError as exc:
                    raise PlatformError("invalid_osc", f"OSC-regel {line_number}: {exc.message}") from exc
                if library != "expect" or assertion not in assertion_schemas:
                    raise PlatformError("invalid_osc", f"OSC-regel {line_number}: ondersteunde checks zijn expect.equals, expect.contains, expect.not_empty en expect.error.")
                try:
                    arguments = coerce_arguments(raw_args, assertion_schemas[assertion])
                except PlatformError as exc:
                    raise PlatformError("invalid_osc", f"OSC-regel {line_number}: {exc.message}") from exc
                source_steps.append(("expect", assertion, arguments, line_number))
                previous_was_command = False
                continue
            saw_command = True
            try:
                name, command, raw_args = parse_invocation(text)
            except PlatformError as exc:
                raise PlatformError("invalid_osc", f"OSC-regel {line_number}: {exc.message}") from exc
            source_steps.append(("command", (name, command, raw_args), None, line_number))
            previous_was_command = True

        temporary_imports: list[str] = []
        try:
            # A declared dependency may be loaded just for this OSC run. Existing session/permanent
            # libraries are reused and are never removed by the script.
            for name, version in dependencies.items():
                loaded = self.libraries.get(name)
                if loaded is None:
                    try:
                        self.import_osl(name)
                    except PlatformError as exc:
                        if exc.code == "unknown_library":
                            raise PlatformError(
                                "missing_dependency",
                                f"OSC vereist {name} v{version}, maar {self.osl_directory / (name + '.osl')} ontbreekt.",
                            ) from exc
                        raise
                    temporary_imports.append(name)
                    loaded = self.libraries[name]
                actual = loaded["manifest"]["version"]
                if actual != version:
                    raise PlatformError("dependency_version_mismatch", f"OSC vereist {name} v{version}, geladen is v{actual}.")

            planned: list[tuple[str, Any, Any, int]] = []
            for kind, first, second, line_number in source_steps:
                if kind in ("expect", "join", "task_expect"):
                    planned.append((kind, first, second, line_number))
                    continue
                if kind == "parallel":
                    task_id, name, command, raw_args = first
                else:
                    name, command, raw_args = first
                if name not in dependencies:
                    raise PlatformError("undeclared_dependency", f"OSC-regel {line_number}: {name!r} is niet als dependency gedeclareerd.")
                loaded = self.libraries[name]
                if kind == "parallel" and "parallel" not in loaded["manifest"]["capabilities"]:
                    raise PlatformError(
                        "capability_denied",
                        f"OSC-regel {line_number}: library {name!r} heeft geen parallel-capability.",
                    )
                schema = loaded["manifest"]["commands"]
                if command not in schema:
                    raise PlatformError("unknown_command", f"OSC-regel {line_number}: onbekend commando {name}.{command}.")
                arguments = coerce_arguments(raw_args, schema[command]["arguments"])
                value = (task_id, loaded, command, arguments) if kind == "parallel" else (loaded, command, arguments)
                planned.append((kind, value, None, line_number))

            output = ["TEMP imports: " + ", ".join(f"{name}@{dependencies[name]}" for name in temporary_imports)] if temporary_imports else []
            last_result: str | None = None
            last_label = ""
            passed = 0
            failed = 0
            task_results: dict[str, str] = {}
            index = 0
            while index < len(planned):
                kind, first, second, line_number = planned[index]
                if kind == "parallel":
                    tasks: list[tuple[str, Any, Any, Any, int]] = []
                    while index < len(planned) and planned[index][0] == "parallel":
                        _, (task_id, loaded, command, arguments), _, task_line = planned[index]
                        if task_id in task_results or any(item[0] == task_id for item in tasks):
                            raise PlatformError("duplicate_task", f"OSC-regel {task_line}: task-id {task_id!r} is dubbel.")
                        tasks.append((task_id, loaded, command, arguments, task_line))
                        index += 1
                    if index >= len(planned) or planned[index][0] != "join":
                        raise PlatformError("invalid_osc", "Parallelle taken moeten worden afgesloten met join.")
                    index += 1
                    with ThreadPoolExecutor(max_workers=len(tasks), thread_name_prefix="ptp-osc") as executor:
                        futures = {
                            executor.submit(self.invoke, loaded, command, arguments, task_id=task_id): (task_id, loaded, command, task_line)
                            for task_id, loaded, command, arguments, task_line in tasks
                        }
                        for future in as_completed(futures):
                            task_id, loaded, command, task_line = futures[future]
                            try:
                                task_results[task_id] = future.result()
                            except PlatformError as exc:
                                task_results[task_id] = f"FOUT [{exc.code}]: {exc.message}"
                            output.append(f"TASK [{task_id} {loaded['manifest']['library']}.{command}]: {task_results[task_id]}")
                            if error_policy == "stop" and task_results[task_id].startswith("FOUT ["):
                                for other in futures:
                                    if other is not future:
                                        other.cancel()
                                break
                    continue
                if kind == "join":
                    raise PlatformError("invalid_osc", f"OSC-regel {line_number}: join zonder parallelle taken.")
                if kind == "task_expect":
                    task_id, assertion = first
                    last_result = task_results.get(task_id)
                    last_label = task_id
                    expected = second
                else:
                    if kind == "command":
                        loaded, command, arguments = first
                        last_label = f"{loaded['manifest']['library']}.{command}"
                        last_result = self.invoke(loaded, command, arguments)
                        output.append(f"RUN [{last_label}]: {last_result}")
                        next_is_expect = index + 1 < len(planned) and planned[index + 1][0] == "expect"
                        if last_result.startswith("FOUT [") and not next_is_expect:
                            output[-1] = f"OSC-regel {line_number}: {last_result}"
                            break
                        index += 1
                        continue
                    assertion = first
                    expected = second
                actual_error = re.match(r"^FOUT \[([a-z0-9_]+)\]:", last_result or "")
                if assertion == "error":
                    ok = actual_error is not None and actual_error.group(1) == expected["code"]
                    detail = f"error code {expected['code']}"
                elif assertion == "not_empty":
                    ok = last_result is not None and not actual_error and bool(last_result.strip())
                    detail = "non-empty result"
                elif assertion == "equals":
                    ok = last_result is not None and not actual_error and last_result == expected["value"]
                    detail = f"exactly {expected['value']!r}"
                else:
                    ok = last_result is not None and not actual_error and expected["value"] in last_result
                    detail = f"contains {expected['value']!r}"
                if ok:
                    passed += 1
                    output.append(f"PASS [{last_label}]: {detail}")
                else:
                    failed += 1
                    output.append(f"FAIL [{last_label}]: expected {detail}; got {(last_result or '')!r}")
                last_result = None
                index += 1
            if passed or failed:
                output.append(f"OSC check: {passed} PASS, {failed} FAIL")
            return "\n".join(output)
        finally:
            for name in reversed(temporary_imports):
                loaded = self.libraries.pop(name, None)
                if loaded is not None and not loaded.get("permanent"):
                    shutil.rmtree(Path(loaded["root"]).parent, ignore_errors=True)

    # OSL request protocol, handshake, composition, and result validation
    def invoke(self, library: dict[str, Any], command: str, arguments: dict[str, Any], *,
               filesystem_root: Path | None = None, require_success: bool = False,
               task_id: str | None = None, composition_depth: int = 0,
               composition_stack: tuple[str, ...] | None = None) -> str:
        manifest = library["manifest"]
        library_root: Path = library["root"]
        request_id = str(uuid.uuid4())
        if composition_depth > MAX_COMPOSITION_DEPTH:
            raise PlatformError("composition_depth", "De maximale OSL-compositiediepte is overschreden.")
        composition_stack = composition_stack or (manifest["library"],)
        active_filesystem_root = filesystem_root if filesystem_root is not None else self._require_path("path_filesystem")
        request = {
            "protocol": PTP_PROTOCOL_VERSION,
            "request_id": request_id,
            "task_id": task_id or request_id,
            "command": command,
            "arguments": arguments,
            "library": manifest["library"],
            "version": manifest["version"],
            "capabilities": list(manifest["capabilities"]),
            "commands": sorted(manifest["commands"]),
            "composition_depth": composition_depth,
            "composition_stack": list(composition_stack),
        }
        runtime_rel = safe_archive_path(manifest["runtime"])
        runtime = library_root.joinpath(*runtime_rel.parts)
        argv = [str(runtime)]
        entrypoint = manifest.get("entrypoint")
        if entrypoint:
            argv.append(str(library_root.joinpath(*safe_archive_path(entrypoint).parts)))
        # Development compatibility only: execute the actual OSL source in a real child process on non-Windows hosts.
        if os.name != "nt" and runtime.suffix.lower() == ".exe":
            argv = [sys.executable] + ([str(library_root.joinpath(*safe_archive_path(entrypoint).parts))] if entrypoint else [])
        creationflags = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
        child_env = os.environ.copy()
        child_env[FILESYSTEM_ENV] = str(active_filesystem_root)
        child_env[PROJECTXODEON_FILESYSTEM_ENV] = str(active_filesystem_root)
        try:
            proc = subprocess.Popen(argv, cwd=library_root, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
                                    bufsize=1, creationflags=creationflags, start_new_session=(os.name != "nt"),
                                    env=child_env)
        except OSError as exc:
            raise PlatformError("osl_start_failed", f"OSL-proces kon niet starten: {exc}.") from exc
        job: WindowsJob | None = None
        if os.name == "nt":
            try:
                job = WindowsJob(proc)
            except OSError as exc:
                proc.kill()
                proc.wait()
                raise PlatformError("osl_start_failed", f"OSL kon niet aan een Windows Job Object worden gekoppeld: {exc}.") from exc
        messages: queue.Queue[tuple[str, str | None]] = queue.Queue()
        stdout_finished = threading.Event()

        def read_stdout() -> None:
            assert proc.stdout is not None
            try:
                while True:
                    line = proc.stdout.readline(MAX_PROTOCOL_LINE_CHARS + 1)
                    if not line:
                        break
                    if len(line) > MAX_PROTOCOL_LINE_CHARS:
                        messages.put(("too_large", None))
                        return
                    messages.put(("line", line))
            finally:
                messages.put(("eof", None))
                stdout_finished.set()

        def read_stderr() -> None:
            assert proc.stderr is not None
            for _line in proc.stderr:
                pass

        threading.Thread(target=read_stdout, name="osl-stdout", daemon=True).start()
        threading.Thread(target=read_stderr, name="osl-stderr", daemon=True).start()
        started = time.monotonic()
        ready_at: float | None = None
        last_active: float | None = None
        heartbeat_seen = False
        result: dict[str, Any] | None = None
        try:
            assert proc.stdin is not None
            try:
                proc.stdin.write(json.dumps(request, ensure_ascii=False, separators=(",", ":")) + "\n")
                proc.stdin.flush()
            except OSError as exc:
                raise ProtocolError("process_exit", f"OSL-proces stopte voordat het verzoek kon worden verzonden: {exc}.") from exc
            while result is None:
                now = time.monotonic()
                if ready_at is None and now - started > STARTUP_TIMEOUT:
                    raise ProtocolError("startup_timeout", "OSL gaf binnen 10 seconden geen ready-bericht.")
                if ready_at is not None and last_active is not None and now - last_active > HEARTBEAT_TIMEOUT:
                    raise ProtocolError("heartbeat_timeout", "OSL stuurde 8 seconden geen heartbeat; proces beëindigd.")
                try:
                    event, line = messages.get(timeout=0.1)
                except queue.Empty:
                    if proc.poll() is not None and messages.empty():
                        raise ProtocolError("missing_result", "OSL stopte zonder geldig result-bericht.")
                    continue
                if event == "too_large":
                    raise ProtocolError("oversized_message", "OSL-bericht overschrijdt de limiet van 1.000.000 tekens.")
                if event == "eof":
                    if proc.poll() is not None:
                        raise ProtocolError("missing_result", "OSL sloot stdout voordat een result-bericht was ontvangen.")
                    continue
                assert line is not None
                try:
                    message = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ProtocolError("invalid_json", f"OSL stuurde geen geldige JSON-regel: {exc}.") from exc
                if not isinstance(message, dict) or message.get("request_id") != request_id:
                    raise ProtocolError("invalid_protocol", "OSL-bericht mist het juiste request_id.")
                kind = message.get("type")
                now = time.monotonic()
                if ready_at is None:
                    if kind != "ready":
                        raise ProtocolError("invalid_protocol", "OSL moet eerst een ready-bericht sturen.")
                    required_ready = {"protocol", "library", "version", "capabilities", "commands"}
                    if not required_ready.issubset(message):
                        raise ProtocolError("invalid_handshake", "OSL-handshake mist verplichte v3-velden.")
                    if message.get("protocol") != PTP_PROTOCOL_VERSION:
                        raise ProtocolError("protocol_mismatch", "OSL-handshake gebruikt geen ProjectXodeon v3.")
                    if message.get("library") != manifest["library"] or message.get("version") != manifest["version"]:
                        raise ProtocolError("invalid_handshake", "OSL-handshake noemt een andere library of versie dan het manifest.")
                    if (not isinstance(message.get("capabilities"), list)
                            or set(message["capabilities"]) != set(manifest["capabilities"])
                            or not isinstance(message.get("commands"), list)
                            or set(message["commands"]) != set(manifest["commands"])):
                        raise ProtocolError("invalid_handshake", "OSL-handshake komt niet overeen met het manifest.")
                    ready_at = now
                    last_active = now
                    continue
                if kind == "active":
                    if last_active is not None and now - last_active > HEARTBEAT_INTERVAL_LIMIT:
                        raise ProtocolError("heartbeat_interval", "OSL overschreed het maximuminterval van 2 seconden tussen heartbeats.")
                    last_active = now
                    if not heartbeat_seen:
                        print("[OSL heartbeat ontvangen]", flush=True)
                        heartbeat_seen = True
                elif kind == "call":
                    if "compose" not in manifest["capabilities"]:
                        raise ProtocolError("capability_denied", "OSL stuurde een call zonder de compose-capability.")
                    call_id = message.get("call_id")
                    target = message.get("library")
                    version = message.get("version")
                    nested_command = message.get("command")
                    nested_arguments = message.get("arguments")
                    if (not isinstance(call_id, str) or not re.fullmatch(r"[a-z][a-z0-9_-]*", call_id)
                            or not isinstance(target, str) or not LIBRARY_RE.fullmatch(target)
                            or not isinstance(version, str) or not isinstance(nested_command, str)
                            or not isinstance(nested_arguments, dict)):
                        raise ProtocolError("invalid_call", "OSL-call bevat ongeldige velden.")
                    if target in composition_stack:
                        raise ProtocolError("composition_cycle", "Circulaire OSL-compositie is niet toegestaan.")
                    if f"{target}@{version}" not in manifest.get("dependencies", []):
                        raise ProtocolError("dependency_denied", "OSL-call staat niet in de gedeclareerde dependencies.")
                    nested = self.libraries.get(target)
                    if nested is None or nested["manifest"]["version"] != version:
                        raise ProtocolError("dependency_unavailable", f"OSL dependency {target}@{version} is niet geladen.")
                    nested_schema = nested["manifest"]["commands"].get(nested_command)
                    if nested_schema is None:
                        raise ProtocolError("unknown_command", f"Onbekend nested commando {target}.{nested_command}.")
                    nested_arguments = coerce_arguments(nested_arguments, nested_schema["arguments"])
                    try:
                        nested_result = self.invoke(
                            nested, nested_command, nested_arguments,
                            filesystem_root=filesystem_root, task_id=call_id,
                            composition_depth=composition_depth + 1,
                            composition_stack=composition_stack + (target,),
                        )
                        call_result = {"success": True, "terminal": nested_result, "error": None}
                    except (PlatformError, ProtocolError) as exc:
                        code = exc.code
                        call_result = {"success": False, "terminal": None, "error": {"code": code, "message": exc.message}}
                    assert proc.stdin is not None
                    proc.stdin.write(json.dumps({
                        "type": "call_result", "request_id": request_id, "call_id": call_id, **call_result
                    }, ensure_ascii=False, separators=(",", ":")) + "\n")
                    proc.stdin.flush()
                elif kind == "result":
                    if not heartbeat_seen:
                        raise ProtocolError("invalid_protocol", "OSL stuurde geen active-heartbeat vóór result.")
                    if last_active is not None and now - last_active > HEARTBEAT_INTERVAL_LIMIT:
                        raise ProtocolError("heartbeat_interval", "OSL stuurde geen heartbeat binnen 2 seconden vóór result.")
                    required_fields = {"request_id", "type", "success", "terminal", "data", "error"}
                    if not required_fields.issubset(message):
                        raise ProtocolError("invalid_result", "result mist een verplicht protocolveld.")
                    if not isinstance(message.get("success"), bool):
                        raise ProtocolError("invalid_result", "result.success moet true of false zijn.")
                    if message["success"]:
                        if message.get("terminal") is not None and not isinstance(message.get("terminal"), str):
                            raise ProtocolError("invalid_result", "result.terminal moet tekst of null zijn.")
                        if message.get("error") is not None:
                            raise ProtocolError("invalid_result", "Bij success=true moet error null zijn.")
                    else:
                        error = message.get("error")
                        if (message.get("terminal") is not None or not isinstance(error, dict)
                                or not isinstance(error.get("code"), str) or not isinstance(error.get("message"), str)):
                            raise ProtocolError("invalid_result", "Een foutresultaat moet terminal=null en een error-object met code en message bevatten.")
                    result = message
                else:
                    raise ProtocolError("invalid_protocol", f"Onbekend OSL-berichttype: {kind!r}.")
            try:
                assert proc.stdin is not None
                proc.stdin.close()
                proc.wait(timeout=2.0)
            except subprocess.TimeoutExpired:
                raise ProtocolError("process_did_not_exit", "OSL-proces bleef na result actief; proces beëindigd.")
            if proc.returncode != 0:
                raise ProtocolError("invalid_result", f"OSL sloot af met exitcode {proc.returncode}; stderr-details zijn verborgen.")
            if not stdout_finished.wait(timeout=0.5):
                raise ProtocolError("invalid_protocol", "OSL sloot stdout niet na het result-bericht.")
            while True:
                try:
                    event, _line = messages.get_nowait()
                except queue.Empty:
                    break
                if event == "eof":
                    continue
                if event == "too_large":
                    raise ProtocolError("oversized_message", "OSL-bericht na result overschrijdt de limiet van 1.000.000 tekens.")
                raise ProtocolError("invalid_protocol", "OSL stuurde een extra stdout-bericht na het finale result.")
            if result["success"]:
                return result.get("terminal") or ""
            error = result["error"]
            code = error.get("code", "osl_error")
            message = error.get("message", "Onbekende OSL-fout.")
            if require_success:
                raise PlatformError("pimport_probe_failed", f"Declared command {manifest['library']}.{command} failed: {code}: {message}")
            return f"FOUT [{code}]: {message}"
        except ProtocolError as exc:
            self._terminate_process(proc, job)
            raise PlatformError(exc.code, exc.message) from exc
        finally:
            if proc.poll() is None:
                self._terminate_process(proc, job)
            if job is not None:
                job.close()
            for stream in (proc.stdin, proc.stdout, proc.stderr):
                try:
                    if stream and not stream.closed:
                        stream.close()
                except OSError:
                    pass

    # OSL process cleanup
    @staticmethod
    def _terminate_process(proc: subprocess.Popen[str], job: WindowsJob | None) -> None:
        try:
            if os.name == "nt" and job is not None:
                job.terminate()
                if proc.poll() is not None:
                    return
            elif proc.poll() is not None:
                return
            elif os.name != "nt":
                os.killpg(proc.pid, signal.SIGKILL)
            else:
                proc.kill()
        except (OSError, ProcessLookupError):
            try:
                proc.kill()
            except OSError:
                pass
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()

    def close(self) -> None:
        shutil.rmtree(self.session_dir, ignore_errors=True)


# Interactive command-line entry point
def main() -> int:
    try:
        terminal = Terminal()
    except PlatformError as exc:
        print(f"FOUT [{exc.code}]: {exc.message}")
        return 1
    print("ProjectXodeon")
    print("Typ 'help' voor commando's of 'path' om mappen te bekijken en in te stellen.")
    for warning in terminal.startup_warnings:
        print(f"WAARSCHUWING: {warning}")
    try:
        while True:
            try:
                line = input("ProjectXodeon> ")
            except EOFError:
                break
            try:
                output = terminal.dispatch(line)
                if output == "__EXIT__":
                    break
                if output:
                    print(output)
            except PlatformError as exc:
                print(f"FOUT [{exc.code}]: {exc.message}")
            except KeyboardInterrupt:
                print("\nOpdracht onderbroken.")
            except Exception:
                # Keep the terminal alive if an OSL or router operation fails unexpectedly.
                print("FOUT [internal_error]: Interne fout; details verborgen.")
    except KeyboardInterrupt:
        print("\nTerminal afgesloten.")
    finally:
        terminal.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

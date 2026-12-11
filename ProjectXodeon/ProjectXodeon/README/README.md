# ProjectXodeon

ProjectXodeon is a portable command-line host for local OSL libraries and OSC scripts. It validates library metadata, runs each OSL command in a child process, and checks OSL/OSC results.

ProjectXodeon uses the existing PTP v3 OSL protocol for package compatibility. It refuses incompatible v2 packages and does not migrate them automatically. ProjectXodeon is a prototype, not a full operating system or a general sandbox.

**Trust warning:** OSL packages contain executable code. ProjectXodeon does not sandbox OSLs or verify their signatures. Only load packages from sources you trust.

## Project contents

| Path | Purpose |
|---|---|
| <code>intern/hoofdprogramma.py</code> | Self-contained host, protocol, plugin registry, OSC runner, and intended executable entry point. |
| <code>intern/osl-roots/</code> | Permanently installed OSL versions. |
| <code>intern/temp-osl/</code> | Session imports and staging files; stale session data is cleaned at startup. |
| <code>intern/installed-osls.json</code> | Persistent plugin registry, created on first permanent install. |
| <code>paths.json</code> | Created as needed to save changes to the external folder paths beside the app. |

## ZIP and executable layout

The runnable EXE belongs at the top level of the ZIP, beside the three external data folders:

~~~text
ProjectXodeon/
├── ProjectXodeon.exe
├── filesystem/
├── osc/
├── osl/
└── paths.json                    # created when paths are changed
~~~

When the EXE starts, it automatically uses sibling <code>filesystem/</code>, <code>osc/</code>, and <code>osl/</code> folders if they exist. Include the folders in the ZIP even when empty. If one is absent and has no saved path, the relevant command reports <code>path_not_configured</code>. Use the <code>path</code> command to change a folder; changes are saved in <code>paths.json</code> beside the EXE and take precedence over sibling defaults. The EXE does not modify itself.

## Start

For the packaged version, double-click <code>ProjectXodeon.exe</code>. For a source checkout, run <code>python intern/hoofdprogramma.py</code> from the source folder. Type <code>help</code> in the terminal. Type <code>exit</code> or <code>quit</code> to close it.

For the short setup instructions, see [Fast Start](fast_start.md).

Common commands:

- <code>import example</code> loads <code>example.osl</code> from the configured OSL folder for the current session.
- <code>pimport example</code> probes and permanently installs the library from the configured OSL folder.
- <code>example.command name[value]</code> runs a loaded library command.
- <code>oscrun checks/basic</code> runs <code>checks/basic.osc</code> from the configured OSC folder.
- <code>path path_OSL path["C:\\OSL"]</code> changes the OSL archive folder.
- <code>path path_OSC path["C:\\OSC"]</code> changes the OSC script folder.
- <code>path path_filesystem path["C:\\ProjectXodeon data"]</code> changes the folder passed to OSLs.
- <code>path</code> shows the current folders. Selected paths may be anywhere on the computer; missing folders are created. Use <code>path path_OSL path[]</code> (and the other path names) to clear a selection.
- <code>plugin.list</code> lists permanent plugins.

### Executable packaging

<code>intern/hoofdprogramma.py</code> contains the application entry point and is the intended input when packaging the host as an executable. The development staging folder includes a Windows x64 build and ZIP helper.

When frozen, ProjectXodeon locates its writable application data beside the executable. That location must allow the app to create <code>paths.json</code> and the <code>intern/</code> registry, installed-library, and temporary-session data. OSL archives, OSC scripts, and filesystem data remain in the sibling folders; they are not embedded into the executable.

The development staging folder includes <code>build_release.py</code> and <code>requirements-build.txt</code>. These build files are not included in the release ZIP. On 64-bit Windows, install the build dependency and run the builder from the development staging folder:

~~~powershell
python -m venv "will be the exe/.build-venv"
& ".\will be the exe\.build-venv\Scripts\python.exe" -m pip install -r requirements-build.txt
& ".\will be the exe\.build-venv\Scripts\python.exe" build_release.py
~~~

The builder creates <code>will be the exe/ProjectXodeon.exe</code>, runs a startup smoke test, then writes <code>ProjectXodeon.zip</code> with the EXE, sibling data folders, and documentation. PyInstaller bundles the host's Python runtime into the EXE. Each OSL package supplies the runtime named in its manifest. Missing data folders are included as empty folders. The builder excludes development caches and session data. Add <code>--package-only</code> to package an existing EXE without rebuilding it.

The full interface, protocol, registry behavior, OSC syntax, and security limits are described in the [complete project documentation](PROJECTXODEON-DOCUMENTATIE.md). The [OSL and OSC Maker Guide](OSL-OSC-MAKER-GUIDE.md) explains how to prepare packages and scripts.

## Important limits

- OSL packages contain executable code. Only load packages you trust.
- Unexpected internal errors and raw OSL standard-error output are hidden from terminal output to avoid leaking local details.
- <code>PROJECTXODEON_FILESYSTEM_DIR</code> passes the filesystem path to OSLs. <code>PTP_FILESYSTEM_DIR</code> remains available for compatibility with existing OSLs. Neither variable sandboxes OSLs.
- Commands that need an unset folder return <code>path_not_configured</code> and show the exact <code>path</code> command to configure it.
- <code>plugin.upgrade</code> sorts version names as text, not semver.
- OSC preflight rejects a parallel task unless its OSL declares the <code>parallel</code> capability. It checks the full script before starting commands.
- Registry changes are serialized. Interrupted removals are recovered at startup from the registry commit state.
- OSL packages may need a runtime suitable for each target platform.

See [ROADMAP.md](ROADMAP.md) for known gaps. The release archive omits the build script, virtual environment, development test scripts, and detailed test report.

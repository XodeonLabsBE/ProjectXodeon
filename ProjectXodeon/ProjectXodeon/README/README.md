# ProjectXodeon

ProjectXodeon is a portable command-line host for local OSL libraries and OSC scripts. It validates library metadata, runs each OSL command in a child process, and checks OSL/OSC results.

ProjectXodeon uses the existing PTP v3 OSL protocol for package compatibility. It refuses incompatible v2 packages and does not migrate them automatically. ProjectXodeon is a prototype, not a full operating system or a general sandbox.

**Trust warning:** OSL packages contain executable code. ProjectXodeon does not sandbox OSLs or verify their signatures. Only load packages from sources you trust.

Start with [Quick start](../fast_start.md). The Windows package includes `collections`, `convert`, `echo`, `json`, `math`, `random`, `system`, `text`, `time` and `validate`. The English prompt lists the available archives without running them.

## Project contents

| Path | Purpose |
|---|---|
| `ProjectXodeon.exe` | Portable Windows terminal. |
| `osl/` | The ten included OSL libraries and their runtimes. |
| `osc/welcome.osc` | Example script using the echo, math and text libraries. |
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

When the EXE starts, it automatically uses sibling <code>filesystem/</code>, <code>osc/</code>, and <code>osl/</code> folders if they exist. Extract the whole ZIP before starting the terminal. If one is absent and has no saved path, the relevant command reports <code>path_not_configured</code>. Use the <code>path</code> command to change a folder; changes are saved in <code>paths.json</code> beside the EXE and take precedence over sibling defaults. The EXE does not modify itself.

## Start

Open <code>ProjectXodeon.exe</code> in the extracted folder. Type <code>help</code> in the terminal. Type <code>exit</code> or <code>quit</code> to close it.

For the short setup instructions, see [Quick start](../fast_start.md).

## Common commands

- <code>osl.list</code> lists available OSL archives in the selected folder.

- <code>import echo</code> loads <code>echo.osl</code> from the configured OSL folder for the current session.
- <code>pimport text</code> probes and permanently installs the library from the configured OSL folder.
- <code>echo.echo text[hello]</code> runs a loaded library command.
- <code>oscrun welcome</code> runs <code>welcome.osc</code> from the configured OSC folder.
- <code>path path_OSL path["C:\\OSL"]</code> changes the OSL archive folder.
- <code>path path_OSC path["C:\\OSC"]</code> changes the OSC script folder.
- <code>path path_filesystem path["C:\\ProjectXodeon data"]</code> changes the folder passed to OSLs.
- <code>path</code> shows the current folders. Selected paths may be anywhere on the computer; missing folders are created. Use <code>path path_OSL path[]</code> (and the other path names) to clear a selection.
- <code>plugin.list</code> lists permanent plugins.

## Portable storage

ProjectXodeon writes folder settings, installed libraries and temporary session data next to the executable. Extract it into a writable folder. Each bundled library supplies its own runtime.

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

# Portable Terminal Platform v3

PTP is a portable command-line host for local OSL libraries and OSC scripts. It validates library metadata, runs each OSL command in a child process, and checks OSL/OSC results.

PTP v3 requires protocol version 3. It refuses incompatible v2 packages and does not migrate them automatically. PTP is a prototype, not a full operating system or a general sandbox.

**Trust warning:** OSL packages contain executable code. PTP does not sandbox OSLs or verify their signatures. Only load packages from sources you trust.

## Project contents

| Path | Purpose |
|---|---|
| <code>start.bat</code> | Windows launcher for the bundled Python runtime. |
| <code>intern/hoofdprogramma.py</code> | Self-contained host, protocol, plugin registry, and OSC runner. |
| <code>intern/runtime/</code> | Bundled Windows Python runtime and license. |
| <code>intern/osl-roots/</code> | Permanently installed OSL versions. |
| <code>intern/temp-osl/</code> | Session imports and staging files. |
| <code>intern/installed-osls.json</code> | Persistent plugin registry, created on first permanent install. |
| <code>osl/</code> | Input directory for OSL archives. |
| <code>osc/</code> | Input directory for OSC scripts. |
| <code>filesystem/</code> | Portable user data passed to OSL processes. |

The current working copy has zero <code>.osl</code> archives, zero <code>.osc</code> scripts, and an empty <code>filesystem/</code> folder. This is the intended clean starting state.

## Start

On Windows, run <code>start.bat</code>. Type <code>help</code> in the terminal. Type <code>exit</code> or <code>quit</code> to close it.

Common commands:

- <code>import example</code> loads <code>osl/example.osl</code> for the current session.
- <code>pimport example</code> probes and permanently installs the library.
- <code>example.command name[value]</code> runs a loaded library command.
- <code>oscrun checks/basic</code> runs <code>osc/checks/basic.osc</code>.
- <code>plugin.list</code> lists permanent plugins.

The full interface, protocol, registry behavior, OSC syntax, and security limits are described in the [complete project documentation](../../PTP-PROJECTDOCUMENTATIE.md). The [OSL and OSC Maker Guide](../../OSL-OSC-MAKER-GUIDE.md) explains how to prepare packages and scripts.

## Important limits

- OSL packages contain executable code. Only load packages you trust.
- Unexpected internal errors and raw OSL standard-error output are hidden from terminal output to avoid leaking local details.
- <code>PTP_FILESYSTEM_DIR</code> passes the portable storage path; it does not sandbox OSLs.
- <code>plugin.upgrade</code> sorts version names as text, not semver.
- OSC preflight rejects a parallel task unless its OSL declares the <code>parallel</code> capability. It checks the full script before starting commands.
- Registry changes are serialized. Interrupted removals are recovered at startup from the registry commit state.
- The bundled runtime targets Windows. A different host Python does not make every OSL runtime portable.

See [ROADMAP.md](ROADMAP.md) for known gaps. The release archive omits the development test scripts and detailed test report.

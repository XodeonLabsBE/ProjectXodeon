# ProjectXodeon — Project Documentation

## 1. Purpose and scope

ProjectXodeon is a portable command-line host. It validates user commands, loads OSL libraries, and runs each OSL command in a separate process. OSC scripts combine OSL commands, run tasks in parallel, and check results.

ProjectXodeon uses the existing PTP v3 OSL protocol. It rejects libraries that do not declare and complete a valid v3 handshake, and does not convert v2 packages automatically. ProjectXodeon has no built-in AI feature and does not download plugins.

**Trust warning:** an OSL package contains executable code. ProjectXodeon does not sandbox OSLs or verify their signatures. Only load packages from sources you trust.

## 2. Project layout and executable packaging

The host is a self-contained Python entry point at <code>intern/hoofdprogramma.py</code>. It contains the terminal and is the intended entry point for an executable build. The development staging folder provides a Windows x64 PyInstaller and ZIP builder with startup and archive checks.

| Path | Role |
|---|---|
| <code>intern/hoofdprogramma.py</code> | Contains path and archive validation, argument parsing, the registry, plugin management, OSC execution, OSL protocol handling, and the interactive terminal. |
| <code>intern/osl-roots/</code> | Permanent OSL installations, grouped by library and version. |
| <code>intern/temp-osl/</code> | Session imports and temporary transaction data; stale session data is cleaned at startup. |
| <code>intern/installed-osls.json</code> | Persistent registry. ProjectXodeon creates it when a permanent library is installed. |
| <code>intern/.registry.lock</code> | Temporary lock used while updating the registry. |
| <code>paths.json</code> | Created as needed to save OSL, OSC, and filesystem path overrides beside the app. |

Extract the Windows ZIP to keep the executable and its data folders together.

~~~text
ProjectXodeon/
├── ProjectXodeon.exe
├── filesystem/
├── osc/                         # includes welcome.osc
├── osl/                         # includes ten OSL archives
└── paths.json                    # created when path overrides are saved
~~~

When frozen, ProjectXodeon uses the executable's containing folder as its application-data root and automatically selects sibling <code>filesystem/</code>, <code>osc/</code>, and <code>osl/</code> folders if present. Include these folders in the ZIP even when empty. A missing sibling folder without a saved override remains unconfigured, and commands that need it report <code>path_not_configured</code>. The <code>path</code> command can select another folder; overrides persist in <code>paths.json</code> beside the executable and do not modify it. The executable's directory must be writable so ProjectXodeon can save that file and create its <code>intern/</code> registry, installed-library, and temporary-session data.

## 3. Start and use ProjectXodeon

Start the extracted <code>ProjectXodeon.exe</code>. The English welcome message lists available libraries. Type <code>exit</code> or <code>quit</code> to close the terminal. The host also closes when it receives end-of-input.

| Command | Action |
|---|---|
| <code>help</code> | Show terminal commands, available archives and loaded libraries. |
| <code>osl.list</code> | List importable archive names in the configured OSL folder without loading them. |
| <code>help echo</code> or <code>help.echo</code> | Show commands from a loaded library. |
| <code>help echo.echo</code> or <code>help.echo.echo</code> | Show one command and its argument schema. |
| <code>import echo</code> | Load <code>echo.osl</code> from the configured OSL folder for this session only. |
| <code>pimport echo</code> | Validate, probe, and permanently install <code>echo.osl</code> from the configured OSL folder. |
| <code>echo.echo text[hello]</code> | Run a command from a loaded library. |
| <code>oscrun welcome</code> | Run the included <code>welcome.osc</code> script from the configured OSC folder. |
| <code>path path_OSL path["C:\\OSL"]</code> | Use another folder for OSL archives. |
| <code>path path_OSC path["C:\\OSC"]</code> | Use another folder for OSC scripts. |
| <code>path path_filesystem path["C:\\ProjectXodeon data"]</code> | Change the folder passed to OSLs as <code>PROJECTXODEON_FILESYSTEM_DIR</code>. |
| <code>path</code> | Show the current OSL, OSC, and filesystem folders; unset paths are shown explicitly. |
| <code>plugin.list</code> | List permanent plugin installations. |
| <code>exit</code> | Close ProjectXodeon and remove this session's temporary directory. |

Arguments use <code>name[value]</code> syntax. Separate arguments with spaces. Use double quotes for values containing spaces or a closing bracket, for example <code>echo.echo text["hello world"]</code>. Inside quoted values, <code>\n</code>, <code>\r</code>, and <code>\t</code> are recognized escapes. Argument names use lowercase letters, digits, and underscores. The host checks required and unknown arguments, then converts values to <code>string</code>, <code>integer</code>, <code>number</code>, or <code>boolean</code> according to the manifest.

The three <code>path</code> commands accept absolute or current-working-directory-relative paths anywhere on the computer. Relative paths are resolved from the current working directory. A missing folder is created. For Windows paths, use doubled backslashes inside the quoted argument (or use forward slashes). Resolved overrides are saved in <code>paths.json</code> beside the app and restored on the next run. The executable itself is not modified. Use <code>path path_OSL path[]</code>, <code>path path_OSC path[]</code>, or <code>path path_filesystem path[]</code> to clear a selection; this disables that path, including any sibling-folder default. A command that needs an unset path reports <code>path_not_configured</code> and shows the command to configure it.

## 4. OSL package format

An OSL is a ZIP archive with the <code>.osl</code> extension. Its filename sets the expected library name: <code>echo.osl</code> in the configured OSL folder must declare <code>"library": "echo"</code>.

The archive contains <code>manifest.json</code>, <code>help.json</code>, the runtime named by the manifest, and any required program files. <code>entrypoint</code> is optional; when present, it points to a file inside the archive.

A manifest declares:

- <code>protocol</code>, which must be the number <code>3</code>;
- <code>library</code> and <code>version</code>;
- a relative <code>runtime</code> path and optional relative <code>entrypoint</code>;
- one or more <code>commands</code> and their argument schemas;
- a non-empty list of unique <code>capabilities</code>;
- optional exact-version <code>dependencies</code>, such as <code>helper@1.0.0</code>.

Known capabilities are <code>commands</code>, <code>compose</code>, and <code>parallel</code>. Unknown, empty, or duplicate capability lists are rejected. The host checks that the library, version, commands, and argument schemas in <code>help.json</code> match the manifest.

The <code>parallel</code> capability is required when an OSC script runs a command as a parallel task. ProjectXodeon checks all script commands and their capabilities during preflight. If any check fails, it rejects the script before starting a command.

Argument schemas support <code>string</code>, <code>integer</code>, <code>number</code>, and <code>boolean</code>, with a <code>required</code> flag. Command and argument names must follow the host's lowercase naming rules.

### Import and installation

<code>import echo</code> extracts the archive into a session directory. The import is temporary and is cleaned up when the terminal closes.

`pimport` validates and extracts the archive into staging. It invokes the command specified by the optional manifest `probe` object. Without one it prefers a command with no required arguments, then falls back to the first declared command with type-based inputs. The host applies the same rules to every library. See the [maker guide](OSL-OSC-MAKER-GUIDE.md) for the probe format and side effects.

Only after a successful probe does ProjectXodeon place the version under <code>intern/osl-roots/</code> and update the registry. If the handshake or probe fails, the host does not install the staged files or update the registry. A <code>success: false</code> result is a failed probe. V2 packages are rejected with a migration error; there is no automatic conversion.

The current archive limits are 100 MB and 2,000 entries. The host rejects unsafe archive paths, duplicate paths, case-colliding paths, encrypted entries, and unsupported special files.

## 5. OSL process protocol

Each OSL command runs in a child process. The host sends one JSON request on standard input. It includes the protocol number, unique request and task IDs, library and version, command, typed arguments, capabilities, command names, and composition state.

The OSL writes JSON lines to standard output in this order:

1. <code>ready</code>, confirming protocol, library, version, capabilities, and commands;
2. one or more <code>active</code> heartbeat messages;
3. one final <code>result</code> message.

The host compares the <code>ready</code> message with the manifest. Missing fields or mismatched values reject the handshake. Standard output is reserved for protocol messages; diagnostic output belongs on standard error. The host drains OSL standard error but does not print its raw contents. Unexpected internal errors also hide exception details, which may contain local paths.

A result has <code>success</code>, <code>terminal</code>, <code>data</code>, and <code>error</code> fields. On success, <code>error</code> must be null and <code>terminal</code> is text or null. On failure, <code>terminal</code> must be null and <code>error</code> must contain a string <code>code</code> and <code>message</code>. The host presents command failures as <code>ERROR [code]: message</code> and keeps the terminal open.

The host enforces these limits:

- startup response within 10 seconds;
- heartbeat intervals no longer than 2 seconds;
- failure after 8 seconds without a heartbeat;
- protocol lines no longer than 1,000,000 characters;
- child process exit within 2 seconds after the final result.

Extra stdout messages after the final result are rejected. On Windows, ProjectXodeon uses a Job Object to terminate an OSL and its child processes together. It also terminates processes after protocol errors and timeouts.

## 6. OSL composition

A library may call another library only through the host-managed <code>call</code> and <code>call_result</code> messages. The calling library must declare the <code>compose</code> capability and list the exact target library and version in <code>dependencies</code>. The target must already be loaded.

The host validates the target name, version, command, and arguments against the target manifest. It rejects undeclared dependencies, unavailable versions, circular calls, and composition deeper than eight levels. The nested command runs through the same OSL process protocol.

## 7. OSC scripts

An OSC is a UTF-8 text file ending in <code>.osc</code>. <code>oscrun</code> accepts only a relative path that resolves inside the configured OSC folder; it rejects absolute paths and traversal outside that directory. Subdirectories are allowed. The extension may be omitted from the command.

Blank lines and lines beginning with <code>#</code> are ignored. Put all <code>requires</code> declarations and the optional error policy before commands. Each library used by the script must have one exact <code>requires library@version</code> declaration. ProjectXodeon checks dependencies, versions, commands, and arguments before starting the first command. A dependency not already loaded may be imported temporarily from the configured OSL folder and is cleaned up after the script.

Example:

~~~text
requires echo@1.0.0
on_error collect

echo.echo text[hello]
expect.contains value[hello]

parallel first = echo.echo text[one]
parallel second = echo.echo text[two]
join
expect first.equals value[one]
expect second.equals value[two]
~~~

Supported checks are:

- <code>expect.equals value[...]</code> — exact result match;
- <code>expect.contains value[...]</code> — result contains the given text;
- <code>expect.not_empty</code> — result contains non-whitespace text;
- <code>expect.error code[...]</code> — the preceding serial command returned that error code.

A serial <code>expect.*</code> check applies to the immediately preceding serial command. After a serial command error, ProjectXodeon permits the next <code>expect.*</code> line to inspect that error. Without such a check, the script stops. A failed check is reported as <code>FAIL</code>; the script may continue.

### Parallel tasks

Adjacent <code>parallel task_id = library.command ...</code> lines form one batch and must be followed by <code>join</code>. Task IDs are unique within the script. Tasks run concurrently; output and results are associated with their IDs. After <code>join</code>, use <code>expect task_id.equals</code>, <code>contains</code>, <code>not_empty</code>, or <code>error</code> to check a task.

<code>on_error collect</code> is the default. It records the results and errors for the batch. <code>on_error stop</code> attempts to cancel other futures after the first task error. Work that has already started can finish before the executor closes, so <code>stop</code> does not guarantee immediate termination of every running task. Process cleanup still applies when an individual OSL command ends or fails.

## 8. Plugin management and registry

The registry uses schema version 3. It records each library's installed versions, active version, enabled state, manifest hash, protocol, capabilities, and installation status.

Available commands:

~~~text
plugin.list
plugin.inspect name[echo]
plugin.enable name[echo] version[1.0.0]
plugin.disable name[echo]
plugin.remove name[echo] version[1.0.0]
plugin.upgrade name[echo]
~~~

<code>enable</code> activates an installed version. <code>disable</code> removes the library from the current host session and preserves its files. <code>remove</code> deletes a version; an enabled active version cannot be removed. Permanent installs use the platform lock for their final file and registry commit. Plugin registry changes use the same lock. Removal first moves the version into a transaction folder, then atomically updates the registry. If the registry update fails, ProjectXodeon restores the version. <code>pimport</code> validates and probes in staging before it commits the files and registry entry.

<code>upgrade</code> selects the last installed version in text sort order. It does not implement semantic version comparison, so versions such as <code>1.9.0</code> and <code>1.10.0</code> may sort in an unexpected order.

Registry writes use a lock and a temporary JSON file followed by atomic replacement. ProjectXodeon waits up to 15 seconds for a lock and treats a lock older than 60 seconds as stale. Mutations read the latest registry while holding the lock, so simultaneous changes do not overwrite each other. Plugin listing reads the latest registry. A running terminal does not automatically reload libraries that another ProjectXodeon process enabled or disabled.

## 9. Portable files and security boundaries

The sibling <code>filesystem/</code> folder is the default when present; its absolute path is passed to OSL processes through <code>PROJECTXODEON_FILESYSTEM_DIR</code>. ProjectXodeon also sets <code>PTP_FILESYSTEM_DIR</code> for compatibility with existing OSLs. The sibling <code>osl/</code> and <code>osc/</code> folders are likewise selected automatically when present. Override them with <code>path path_filesystem path["..."]</code>, <code>path path_OSL path["..."]</code>, or <code>path path_OSC path["..."]</code>. These folders may be elsewhere on the computer; the host still confines OSC file lookup to the selected OSC folder. Overrides persist in <code>paths.json</code> beside the app.

These environment variables are path handoffs, not a sandbox. OSLs are executable programs and can access files or start processes with the permissions of the account running ProjectXodeon. ProjectXodeon's path validation protects its own OSL and OSC import paths; it cannot constrain arbitrary code inside an OSL. Use only OSL packages you trust.

## 10. Recovery, errors, and limitations

At startup, ProjectXodeon checks recorded removal transactions while holding the platform lock. If the registry still lists the version, ProjectXodeon restores its files. If the registry no longer lists it, ProjectXodeon completes the removal. ProjectXodeon also removes recognized stale import/probe stages and temporary registry files. Session extraction is removed on normal terminal exit. If the registry has the wrong schema or invalid data, ProjectXodeon warns and does not load permanent libraries.

Recovery handles ProjectXodeon-managed temporary artifacts. It does not repair every possible manual edit, damaged registry, orphaned permanent directory, or power-loss scenario. Keep backups of <code>intern/installed-osls.json</code> and <code>intern/osl-roots/</code> if you need to preserve installed libraries.

The current project is a prototype. It does not provide code signing, remote package distribution, resource quotas, or a general sandbox. Plugin version selection is not semantic. The packaged host targets Windows x64; each OSL package must include a runtime suitable for its target platform.

## 11. Documentation and distribution status

A Windows x64 build and packaging script is available in the development staging folder. It creates the intended layout with <code>ProjectXodeon.exe</code> and the <code>filesystem/</code>, <code>osc/</code>, and <code>osl/</code> folders together at the ZIP root, and checks startup and archive integrity. Build the executable on Windows x64; development test scripts and their detailed report remain excluded from the release ZIP.

For practical OSL and OSC authoring steps, see the [ProjectXodeon OSL and OSC Maker Guide](OSL-OSC-MAKER-GUIDE.md). The project overview and known gaps are in the [README](README.md) and [roadmap](ROADMAP.md).

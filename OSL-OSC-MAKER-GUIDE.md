# Project Xodeon v0.3.1 · Library protocol and script grammar

[Runner guide](https://github.com/XodeonLabsBE/ProjectXodeon/wiki/Runner) · [Terminal reference](PTP-PROJECTDOCUMENTATIE.md) · [Library format](#build-a-protocol-v3-osl) · [Runtime messages](#runtime-messages) · [OSC grammar](#osc-script-grammar)

## Build a protocol v3 OSL

An OSL is a ZIP archive with the extension `.osl`. The host reads the package’s manifest and help, validates the requested command and asks the package’s own runtime to execute it. The host does not implement individual library commands.

### Package layout

Place `manifest.json`, `help.json` and the runtime files at their declared locations inside the archive. The two metadata files must be at the root, with no outer directory. Save them as UTF-8 without a BOM. An executable runtime can implement the protocol directly or receive the declared entry point as its first argument.

`manifest.json` identifies the package and specifies its protocol version, runtime, commands, capabilities and optional dependencies. `help.json` repeats `library`, `version` and `commands`. Each help entry includes a string `description` and the same argument names, types and required flags as the manifest. The host uses this information for `help.<library>` and `help.<library>.<command>`.

### Manifest rules

- `protocol` is the integer `3`. Use a lowercase library name beginning with a letter, followed by lowercase letters, digits, underscores or hyphens. The filename stem must match. Avoid host names such as `help` and `plugin`.
- `version` is 1–64 characters. Begin with a letter or digit. Later characters may also include `.`, `_`, `+` and `-`. Do not use consecutive dots. Use a new version for an updated permanent installation.
- `runtime` is a required relative path to an executable in the archive. If supplied, `entrypoint` is a relative path to its first argument. Bundle all supporting runtime files required on Windows x64.
- `capabilities` is a nonempty array of unique supported values. Use `commands` for ordinary libraries, `parallel` to allow OSC parallel tasks and `compose` to request nested calls.
- `dependencies` is an optional array of unique exact identifiers in the form `library@version`. Declare nested call targets and ensure those versions are loaded. This field does not fetch files.
- `commands` is a nonempty object. Each command segment begins with a lowercase letter and continues with lowercase letters, digits or underscores. Dots can separate segments. Argument names follow the same rule without dots.
- Every command has an `arguments` object, including `{}` for a command without inputs. Each argument has a type of `string`, `integer`, `number` or `boolean` and a Boolean `required` flag. Match the names, types and flags in both files. Help must include a description for every command.
- Use regular files and relative paths. Avoid absolute paths, traversal components, symlinks, encryption and duplicate or case-conflicting entries. Limits are 2,000 entries, 100 MiB for the archive and 100 MiB for the uncompressed total.

### Installation probes

`pimport` extracts and validates the package in staging, then executes a declared command using a temporary data directory. A failed runtime response prevents registration. Pick a safe, repeatable command. The directory is not a sandbox.

The optional top-level `probe` object contains a `command` string naming a declared command and an optional `arguments` object. Use command-specific argument **strings**. The host applies the normal schema conversions. Without a probe, the host uses the first command with no required arguments. Otherwise it selects the first command and supplies `false` for required booleans and `1` for other required inputs. Set an explicit probe for specialized formats.

### Runtime messages

The executable starts one child process per invocation, with the package root as its working directory. `PROJECTXODEON_FILESYSTEM_DIR` and `PTP_FILESYSTEM_DIR` point to the selected data directory. The child inherits the user’s permissions. Do not put credentials in the package.

Use UTF-8 JSON, one object per line. Flush each protocol message. Keep stdout exclusively for protocol data. The runner consumes stderr separately. Each response must echo the request’s `request_id`.

1. **Request.** Read one object from stdin. It contains `protocol`, `request_id`, `task_id`, `library`, `version`, `command`, typed `arguments`, `commands`, `capabilities`, `composition_depth` and `composition_stack`.
2. **Ready.** Send `type` equal to `ready` within 10 seconds. Include the protocol, library, version, capabilities and command names matching the manifest.
3. **Active.** Send at least one `active` message, even for an immediate result. Send further heartbeats at intervals of at most two seconds, including the interval before the final result. The host stops an inactive process after eight seconds without a heartbeat.
4. **Result.** Send exactly one `result` with `success`, `terminal`, `data` and `error`. Success requires a Boolean true, a text or null terminal value and null error. Failure requires false, null terminal and an error object with string `code` and `message`. Use `data` for structured values or null. The host displays terminal text and checks the success flag separately.
5. **Exit.** Close stdout and exit with status zero within two seconds. Extra messages, incomplete results and lines over 1,000,000 characters are rejected.

A composing library may send `type` equal to `call` after the handshake. Include the parent request ID, a lowercase `call_id`, the target `library` and exact `version`, `command` and an `arguments` object using terminal-style string inputs. The host checks `compose`, the dependency declaration, the loaded version and the command schema. It rejects cycles and depths above eight. Read the host’s `call_result` from stdin and match its request and call IDs. Use its `success`, `terminal` and `error` fields to decide how to continue.

## OSC script grammar

A script is a sequence of lines in UTF-8 with or without a byte order mark. The runner ignores blank lines and lines beginning with `#` after whitespace is stripped. Save scripts with a `.osc` extension. Use a relative filename inside the configured OSC directory. Subfolders are supported. Absolute paths and parent directory references are invalid.

### Declarations and execution

Put `requires library@version` declarations before commands. Declare every library you call, once, even if it is already loaded. A matching loaded version is reused. Temporary dependencies loaded by the script are released when it ends. The runner reports missing or conflicting versions without downloading anything.

A serial step uses the same `library.command key[value]` grammar as the prompt. The runner checks dependency declarations, command names, arguments, parallel capabilities and task structure before invoking commands. Runtime errors are still possible after those checks.

### Parallel tasks

A batch consists of adjacent `parallel id = library.command ...` lines followed by one `join`. Use unique IDs beginning with a lowercase letter, followed by lowercase letters, digits or underscores. Every participating OSL must declare `parallel`. A missing, extra or misplaced `join`, a duplicate ID or a reference to an unknown task stops validation before commands start. Commands and their argument schemas are checked before execution too.

Place `on_error collect` or `on_error stop` before the tasks. Collect is the default and records batch results. Stop requests cancellation of remaining work after the first task error. A task already running may finish. This setting does not roll back side effects or guarantee that later script steps are skipped.

### Assertions

Use one assertion directly after a serial command. After a batch, use `expect task_id.equals value[...]` or the corresponding assertion with the task’s ID.

| Assertion | Checks |
| --- | --- |
| `expect.equals value[...]` | The successful terminal result matches exactly, including case and number formatting. |
| `expect.contains value[...]` | The successful terminal result contains the given substring. |
| `expect.not_empty` | A successful result contains non-whitespace text. |
| `expect.error code[...]` | The result reports the given error code. |

An unhandled serial command error stops the script. A failed assertion contributes to the final summary. Use `expect.error` to check for a deliberate error. This decision uses the OSL result status. Ordinary text beginning with `ERROR` can still pass a text assertion.

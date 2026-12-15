# Project Xodeon v0.3.1 · Runner guide

[Setup](../fast_start.md) · [Commands](PROJECTXODEON-DOCUMENTATIE.md) · [Protocol and grammar](OSL-OSC-MAKER-GUIDE.md) · [Limitations](ROADMAP.md)

## How the runner works

Project Xodeon separates the terminal, the code that implements a command and the script that coordinates commands. The Windows starter owns the prompt, directory settings, plugin registry and execution lifecycle. Libraries supply the application-specific behavior. Scripts describe a sequence of calls and checks.

| Component | Responsibility |
| --- | --- |
| `ProjectXodeon.exe` | Parses input, checks command schemas, manages imports and starts library processes |
| `folders/osl/` | Holds removable ZIP-format library archives with the `.osl` extension |
| `folders/osc/` | Holds plain-text scripts with the `.osc` extension |
| `folders/filesystem/` | Supplies the default data directory to library processes |
| `fast_start.md` and `README/` | Describe startup, terminal commands, script grammar, the library protocol and limitations |

### From command to response

1. At startup the runner resolves directory settings, prepares its working directories, attempts registry recovery and restores enabled permanent installations. The startup list only scans archive names.
2. The terminal handles control syntax such as import, path selection and script execution. It reserves `help` and `plugin` for host operations and `exit` to close the session. For an ordinary `library.command` call the runner looks up the loaded OSL and the exact command in its manifest.
3. The host checks argument names and required values and converts inputs to the declared types. Missing libraries or invalid inputs stop dispatch before the runtime is invoked.
4. The runner starts the package runtime as a child process. The runtime confirms its identity and capabilities and sends a heartbeat before completing the request.
5. The host validates the structured response and displays the returned terminal text or error. It uses the protocol status for error handling. A string that resembles an error remains text when the call succeeded.
6. At the end of a script the runner unloads only the dependencies it imported for that run. Ending the terminal session removes its temporary extraction directory.

### Three kinds of state

| State | Inspect it with | Lifetime |
| --- | --- | --- |
| Available archive | `plugin.available` | While the file is in the selected directory |
| Loaded library | `help` | During a temporary import or while an installation is enabled in the session |
| Registered version | `plugin.list` and `plugin.inspect` | Until the installed version is removed |

An archive can be available without being loaded. An installed version can remain enabled after its original archive has been removed. The active filesystem directory belongs to the user. It is separate from the temporary directory used for installation probes.

## Add, replace or remove a library

- **Add** a trusted protocol v3 archive to the OSL folder. Its filename must match its manifest, using `<name>.osl` for a library named `<name>`. Enter `plugin.available`, then `import <name>`. Listing files does not execute them.
- **Replace** a temporary library by copying the new archive over the old file after the current command finishes. On the next command the runner checks the source path and file metadata and drops stale session copies. Run `import <name>` again to load the new version. Finish copying before importing.
- **Remove** an unwanted archive from `osl/`. A temporary import disappears on the next command. You can remove all ten starter files. The terminal does not reinstall them.
- **Permanent installations** have their own copy. Deleting the archive leaves that copy installed. Check `plugin.list`, disable the active version and remove it with `plugin.remove` if you also want to uninstall it.

Only load OSLs you trust. They contain executable code and run with your Windows account’s permissions. Read the dependencies of any OSC script before running it.

## Separate reference material

The [OSL catalog](https://github.com/XodeonLabsBE/ProjectXodeon/blob/main/docs/OSL-LIBRARIES.md) describes the ten starter libraries. The [OSC catalog](https://github.com/XodeonLabsBE/ProjectXodeon/blob/main/docs/OSC-SCRIPTS.md) describes five independent scripts. These catalogs are available online. The standalone ZIP contains the runner documentation and empty data folders.

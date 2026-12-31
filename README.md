> Project Xodeon is paused.

# Project Xodeon v0.3.1

[![Download the clean Windows x64 ZIP](windows-button.png)](https://github.com/XodeonLabsBE/ProjectXodeon/raw/refs/heads/main/ProjectXodeon_V0.3.1.zip)

[Website](https://project.xodeonlabs.be/) · [Wiki](https://github.com/XodeonLabsBE/ProjectXodeon/wiki) · [Report a problem](https://github.com/XodeonLabsBE/ProjectXodeon/issues)

Project Xodeon is a portable English-language terminal for Windows 10 and 11 x64. Use it to run commands from local OSL libraries and combine them in OSC scripts. The starter includes its own Python runtime.

## Choose a download

| What you want | Where to get it | What you start with |
| --- | --- | --- |
| A clean workspace | [Windows ZIP](https://github.com/XodeonLabsBE/ProjectXodeon/raw/refs/heads/main/ProjectXodeon_V0.3.1.zip) | The EXE, offline guides and empty folders under `folders/osl/`, `folders/osc/` and `folders/filesystem/` |
| Starter libraries and scripts | [Project Xodeon v0.3.1 on main](https://github.com/XodeonLabsBE/ProjectXodeon/tree/main/Project%20Xodeon%20v0.3.1) | The same EXE and guides, ten removable OSLs, five editable OSC scripts and an empty `folders/filesystem/` |
| One library | [Browse individual OSL files](https://github.com/XodeonLabsBE/ProjectXodeon/tree/main/default%20osl%27s) | Copy the selected `.osl` file into your active `osl/` folder |

For the clean package, choose `ProjectXodeon_V0.3.1.zip`. GitHub’s **Code → Download ZIP** downloads the entire repository. For the ten-library setup, extract the repository and open its **Project Xodeon v0.3.1** subfolder. You can also use that subfolder in a clone of `main`. Keep the executable and its folders together.

## First launch

1. Place the project in a writable folder on your PC or USB drive. Extract archives before starting the application.
2. Open **ProjectXodeon.exe**. Type commands at the `ProjectXodeon>` prompt, one line at a time.
3. Use `path` to locate the active directories, `plugin.available` to list local files and `help` to list terminal operations and loaded libraries.
4. To load a trusted OSL for this session, type `import <name>`, substituting its filename without the extension. Use `help.<name>` to look up its commands.
5. For a script, use `oscrun <file>`. The runner resolves the file inside the selected OSC directory and reads the declared dependencies.
6. Use `exit` to close the terminal. Permanent installations and saved paths persist across restarts.

## Documentation

| Subject | Reference |
| --- | --- |
| Installation and folder settings | [Quick start](https://github.com/XodeonLabsBE/ProjectXodeon/blob/main/ProjectXodeon_V0.3.1/ProjectXodeon_V0.3.1/docs/fast_start.md) |
| Runner architecture and session state | [Runner guide](https://github.com/XodeonLabsBE/ProjectXodeon/blob/main/ProjectXodeon_V0.3.1/ProjectXodeon_V0.3.1/docs/README.md) |
| Commands, settings and errors | [Terminal reference](https://github.com/XodeonLabsBE/ProjectXodeon/blob/main/ProjectXodeon_V0.3.1/ProjectXodeon_V0.3.1/docs/PROJECTXODEON-DOCUMENTATIE.md) |
| Library format, process protocol and script grammar | [OSL and OSC specification](https://github.com/XodeonLabsBE/ProjectXodeon/blob/main/ProjectXodeon_V0.3.1/ProjectXodeon_V0.3.1/docs/OSL-OSC-MAKER-GUIDE.md) |
| Current behavior and limitations | [Version notes](https://github.com/XodeonLabsBE/ProjectXodeon/blob/main/ProjectXodeon_V0.3.1/ProjectXodeon_V0.3.1/docs/ROADMAP.md) |
| Test libraries, commands and inputs | [OSL catalog](https://github.com/XodeonLabsBE/ProjectXodeon/blob/main/ProjectXodeon_V0.3.1/ProjectXodeon_V0.3.1/docs/OSL-LIBRARIES.md) |
| Test scripts, dependencies and purpose | [OSC catalog](https://github.com/XodeonLabsBE/ProjectXodeon/blob/main/ProjectXodeon_V0.3.1/ProjectXodeon_V0.3.1/docs/OSC-SCRIPTS.md) |

## Library management

- **Add** a trusted protocol v3 archive to the OSL folder. Its filename must match its manifest, using `<name>.osl` for a library named `<name>`. Enter `plugin.available`, then `import <name>`. Listing files does not execute them.
- **Replace** a temporary library by copying the new archive over the old file after the current command finishes. On the next command the runner checks the source path and file metadata and drops stale session copies. Run `import <name>` again to load the new version. Finish copying before importing.
- **Remove** an unwanted archive from `osl/`. A temporary import disappears on the next command. You can remove all ten starter files. The terminal does not reinstall them.
- **Permanent installations** have their own copy. Deleting the archive leaves that copy installed. Check `plugin.list`, disable the active version and remove it with `plugin.remove` if you also want to uninstall it.

Only load OSLs you trust. They contain executable code and run with your Windows account’s permissions. Read the dependencies of any OSC script before running it.

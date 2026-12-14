# Project Xodeon v0.3.1 · Setup and first launch

Project Xodeon is a portable English-language terminal for Windows 10 and 11 x64. Use it to run commands from local OSL libraries and combine them in OSC scripts. The starter includes its own Python runtime.

## Choose a download

| What you want | Where to get it | What you start with |
| --- | --- | --- |
| A clean workspace | [Windows ZIP](https://github.com/XodeonLabsBE/ProjectXodeon/raw/refs/heads/main/ProjectXodeon_V0.3.1.zip) | The EXE, offline guides and empty `osl/`, `osc/` and `filesystem/` folders |
| Starter libraries and scripts | [Project Xodeon v0.3.1 on main](https://github.com/XodeonLabsBE/ProjectXodeon/tree/main/Project%20Xodeon%20v0.3.1) | The same EXE and guides, ten removable OSLs, five editable OSC scripts and an empty `filesystem/` |
| One library | [Browse individual OSL files](https://github.com/XodeonLabsBE/ProjectXodeon/tree/main/default%20osl%27s) | Copy the selected `.osl` file into your active `osl/` folder |

For the clean package, choose `ProjectXodeon_V0.3.1.zip`. GitHub’s **Code → Download ZIP** downloads the entire repository. For the ten-library setup, extract the repository and open its **Project Xodeon v0.3.1** subfolder. You can also use that subfolder in a clone of `main`. Keep the executable and its folders together.

## First launch

1. Place the project in a writable folder on your PC or USB drive. Extract archives before starting the application.
2. Open **ProjectXodeon.exe**. Type commands at the `ProjectXodeon>` prompt, one line at a time.
3. Use `path` to locate the active directories, `plugin.available` to list local files and `help` to list terminal operations and loaded libraries.
4. To load a trusted OSL for this session, type `import <name>`, substituting its filename without the extension. Use `help.<name>` to look up its commands.
5. For a script, use `oscrun <file>`. The runner resolves the file inside the selected OSC directory and reads the declared dependencies.
6. Use `exit` to close the terminal. Permanent installations and saved paths persist across restarts.

## Folder settings

`path` reports the paths in use. The defaults are `osl/` for library archives, `osc/` for scripts and `filesystem/` for data. Without a saved configuration the Windows starter creates missing default folders beside the EXE. This matters when a Git client omits empty folders.

To use another location, substitute your own paths in these commands.

```text
path path_OSL path["C:/Xodeon/osl"]
path path_OSC path["C:/Xodeon/osc"]
path path_filesystem path["C:/Xodeon/filesystem"]
path
```

The runner creates missing directories and saves your choices in `paths.json` beside the EXE. Relative inputs resolve from the working directory. Use forward slashes or double each backslash inside quotes. Saved settings override the defaults.

`path path_OSL path[]` disables the OSL location. To re-enable it, set an explicit path. The same syntax works for `path_OSC` and `path_filesystem`. After moving a USB drive, check for old drive letters.

## Upgrading an existing copy

Close the terminal and keep a backup of your archives, scripts and data. Extract v0.3.1 into a fresh writable folder. Open it, check `path`, then bring over the files you need. Reinstall permanent libraries from trusted archives. Avoid copying old session, lock or staging files.

[Runner guide](README/README.md) · [Command reference](README/PROJECTXODEON-DOCUMENTATIE.md) · [Troubleshooting](README/PROJECTXODEON-DOCUMENTATIE.md#troubleshooting)

# Project Xodeon v0.3.1 · Command reference

[Quick start](https://github.com/XodeonLabsBE/ProjectXodeon/wiki/Getting-started) · [Guides](README.md) · [OSL and OSC formats](OSL-OSC-MAKER-GUIDE.md)

## Terminal commands

Enter commands in Project Xodeon after opening the EXE. Replace angle-bracket placeholders with names from your own session. Use lowercase command and library names.

| Command | Effect |
| --- | --- |
| `help` | List built-in operations, available archives and loaded versions. |
| `help.<library>` or `help <library>` | Read the loaded library’s command descriptions. |
| `help.<library>.<command>` or `help <library>.<command>` | Display the argument names, types and required fields. |
| `path` | Show the three configured directories. |
| `path <key> path["<directory>"]` | Set a directory. Keys are `path_OSL`, `path_OSC` and `path_filesystem`. Use `path[]` to disable one. |
| `plugin.available` | Scan the selected directory for regular OSL files with usable names. This does not validate or load them. |
| `import <library>` | Load a local archive for the session. Omit the extension. |
| `pimport <library>` | Validate an archive, run a real probe command and install it persistently. |
| `<library>.<command> key[value]` | Run a command declared by a loaded OSL. Use only its declared arguments. |
| `oscrun <file>` | Execute an OSC file from the selected script directory. |
| `exit` | End the session and release its temporary imports. |

The host provides terminal operations and the `help` and `plugin` namespaces. Library commands come from OSL manifests and run through their supplied runtimes. Copying an archive into the folder makes it discoverable. Use `import` before calling its commands interactively. An OSC file can load a dependency for the duration of a script.

## Arguments

Write one `name[value]` per argument with spaces between arguments. Each name may appear once. Enclose values with spaces or square brackets in double quotes. Inside quotes, use `\"` for a double quote, `\\` for a backslash and `\n`, `\r` or `\t` for control characters. Unquoted values cannot contain nested brackets.

| Type | Input |
| --- | --- |
| `string` | Text, including an empty string when the library allows it |
| `integer` | A signed or unsigned decimal integer |
| `number` | A finite floating-point number |
| `boolean` | `true` or `false`, case-insensitive |

The host validates names, missing arguments and basic types. The library validates meaning, such as whether a string contains valid JSON. Read `help.json` through the help command for the installed version.

## Permanent installations

`plugin.available` lists files, `help` shows the loaded session and `plugin.list` shows the installation registry. These lists can differ.

| Command | Effect |
| --- | --- |
| `plugin.list` | Read installed names, versions, active version and enabled state. |
| `plugin.inspect name[<library>]` | Read the registry entry for the selected library as JSON. |
| `plugin.disable name[<library>]` | Unload and disable the active installation without deleting its files. |
| `plugin.enable name[<library>] version[<version>]` | Validate and activate the specified installed version. |
| `plugin.upgrade name[<library>]` | Select the last installed version in text sort order. This does not download anything or compare semantic versions. |
| `plugin.remove name[<library>] version[<version>]` | Remove one installed version. Disable it first if active and enabled. |

For a permanent installation, start a fresh session with the archive present. Substitute its name for `<library>` in this sequence. The archive stays in `osl/`.

```text
pimport <library>
plugin.list
plugin.inspect name[<library>]
plugin.disable name[<library>]
```

Choose `plugin.enable name[<library>] version[<version>]` to use it again, or `plugin.remove name[<library>] version[<version>]` to uninstall that version. Check the installed version first. Avoid installing over a temporary import of the same version. Close and reopen the terminal if needed.

## Where the runner stores state

| Location beside the EXE | Contents |
| --- | --- |
| `paths.json` | Saved folder overrides, written when a folder setting changes |
| `intern/installed-osls.json` | Versioned registry of permanent installations |
| `intern/osl-roots/` | Extracted permanent packages grouped by name and version |
| `intern/temp-osl/` | Session directories, installation staging and temporary probe storage |
| `intern/.registry.lock` | Short-lived registry write lock |

The runner stages installations and commits them after a successful probe. It uses a lock and temporary files for registry updates. At startup it can recover interrupted removals and clean recognized stale stages. Avoid editing registry files by hand. Reopen other sessions after changing an installation because their loaded state can be older than the registry.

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

## Troubleshooting

| Symptom or code | What to check |
| --- | --- |
| No OSL archives found | Normal with the clean ZIP. Run `path`, add a trusted file to the selected OSL directory and run `plugin.available`. Check for an extra `.zip` extension. |
| `plugin.list` is empty | No permanent installations exist. Use `plugin.available` for files or `help` for temporary imports. |
| `unknown_library` | Import the library by its filename stem. If you replaced its file, import the new copy. |
| `unknown_command` or `unknown_help` | Check `help` and the loaded library’s own help. Use `plugin.available` to list archives. |
| `unknown_argument`, `missing_argument` or `wrong_argument_type` | Match the command’s argument schema. Check the spelling and type of every key. |
| `malformed_argument` or `duplicate_argument` | Check quoting and brackets. Supply each named input once. |
| `path_not_configured` or `configured_path_missing` | Run `path` and set the missing location to an existing writable directory. |
| `unknown_osc` or `invalid_osc` | Check the selected OSC directory, actual extension, encoding and indicated line. Save as UTF-8. Pair each adjacent parallel batch with one `join`. |
| `missing_dependency`, `undeclared_dependency` or `dependency_version_mismatch` | Check `requires` declarations, loaded versions and the OSL folder. Use exact versions. |
| `duplicate_task` or `capability_denied` | Give every task a unique ID and check the package’s capabilities. |
| `duplicate_library` or `duplicate_library_version` | Check `help` and `plugin.list`. Start a fresh session for a temporary conflict or select an installed version. |
| `unknown_plugin`, `unknown_plugin_version` or `active_plugin` | Inspect the registry, check the exact version and disable an active plugin before removal. |
| `invalid_archive` or `invalid_osl` | Check the archive root, filename, runtime, manifest and matching help schema. Do not unpack the OSL in the library folder. |
| `v2_manifest` or `protocol_mismatch` | Obtain a protocol v3 package. Changing a version field alone cannot migrate an old runtime. |
| `invalid_handshake` or `invalid_protocol` | Compare the runtime’s ready message with the manifest. Remove non-protocol output from stdout. |
| `osl_start_failed`, `startup_timeout` or `heartbeat_timeout` | Verify that the runtime and entry point are present and work on Windows x64. Inspect the library in its own development environment. |
| `pimport_probe_failed` | The library rejected the probe. Check the command’s input requirements and the optional manifest probe. |
| Registry or startup warnings | Back up the folder, stop competing sessions and check write access. Try a fresh extraction before restoring trusted libraries. |

When [reporting a problem](https://github.com/XodeonLabsBE/ProjectXodeon/issues), include your Windows version, package source, OSL version, command and exact error. Remove personal paths, private data and credentials.

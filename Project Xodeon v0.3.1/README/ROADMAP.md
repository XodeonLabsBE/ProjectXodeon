# Project Xodeon v0.3.1 · Changes and limitations

## Current behavior

- The Windows starter, help, settings and diagnostics are in English. A library controls its own output language.
- The standalone Windows ZIP contains empty data folders. The extracted project on `main` includes ten removable libraries and five OSC scripts. Neither distribution includes a preconfigured plugin registry.
- `plugin.available` reads the current folder. A temporary import is discarded before the next command when its archive disappears or its file identity, size or timestamps change. Use `import` again after replacing it.
- UTF-8 scripts work with or without a BOM. Validation checks all parallel groups, task references and matching `join` lines before starting any command. The runner evaluates error assertions using the result status, even when successful output begins with `ERROR`.
- Permanent installation can use a probe defined by the package. Startup can recover interrupted removals and recognized stale staging data.

## Known limitations and workarounds

| Area | What to expect |
| --- | --- |
| Trust | OSLs run executable code with your account’s permissions. The host checks structure and protocol, without signature verification or a general sandbox. Review libraries and scripts before use. |
| Platform | This distribution targets Windows x64. Each library supplies a compatible runtime. |
| File changes | The host checks metadata between commands. It does not interrupt an active call or monitor files continuously. Finish copying an archive before importing it. Restart after a replacement that preserves every tracked metadata field. |
| Permanent installations | Replacing a source archive does not update an installed version. Registry changes made by another session do not immediately refresh this session’s loaded code. Reopen the terminal when needed. |
| Version ordering | `plugin.upgrade` sorts text. Choose a version explicitly with `plugin.enable` when numeric order matters. |
| Parallel work | Concurrent tasks can complete in either order. Cancellation cannot undo earlier writes or guarantee that running tasks stop. |
| Recovery | Keep backups. The startup cleanup handles recognized transactions and stages. Manual registry edits, disk damage or power loss can still require a fresh installation. |
| Compatibility | Old v2 libraries need an updated manifest and a compatible runtime. The runner has no automatic v2 conversion or package downloader. |

## Reporting a problem

[Open an issue](https://github.com/XodeonLabsBE/ProjectXodeon/issues) with the Windows version, whether you used the clean ZIP or the starter folder, exact OSL versions and minimal reproduction steps. Include the observed error and what you expected. Omit credentials and personal information.

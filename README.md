# Project Xodeon

**[Download v0.3.1 for Windows x64](https://github.com/XodeonLabsBE/ProjectXodeon/raw/refs/heads/main/ProjectXodeon_V0.3.1.zip)** · 9.8 MB

Use this ZIP for an empty `osl/`, `osc/` and `filesystem/`. The unpacked project directory on GitHub contains optional libraries and an example script.

Project Xodeon is a portable terminal for Windows 10 and 11 x64. The Windows ZIP contains the English terminal, documentation and three empty folders. No libraries, scripts, tests or saved settings are included.

[![Download Project Xodeon for Windows](windows-button.png)](https://github.com/XodeonLabsBE/ProjectXodeon/releases/latest/download/ProjectXodeon-Windows-x64.zip)

[Download the Windows ZIP](https://github.com/XodeonLabsBE/ProjectXodeon/releases/latest/download/ProjectXodeon-Windows-x64.zip) · [Release notes](https://github.com/XodeonLabsBE/ProjectXodeon/releases/latest) · [Website](https://project.xodeonlabs.be/) · [Wiki](https://github.com/XodeonLabsBE/ProjectXodeon/wiki) · [Quick start](ProjectXodeon/ProjectXodeon/fast_start.md) · [Command reference](ProjectXodeon/ProjectXodeon/README/PROJECTXODEON-DOCUMENTATIE.md)

## First launch

Extract **Project Xodeon v0.3.1** into a new writable folder and open **ProjectXodeon.exe**. Type `help` for built-in commands and `path` to see the selected folders. An empty `plugin.available` is expected on first launch.

| Folder | What to add |
| --- | --- |
| `osl/` | Trusted OSL library archives |
| `osc/` | Your OSC scripts |
| `filesystem/` | Data used by your libraries |

You can [download optional libraries](https://github.com/XodeonLabsBE/ProjectXodeon/tree/main/ProjectXodeon/ProjectXodeon/osl) separately. Save an archive in `osl/`, run `plugin.available` and use `import <name>` without the file extension. Only load packages you trust.

## Optional libraries

See the [OSL command examples](https://github.com/XodeonLabsBE/ProjectXodeon/wiki/OSL-libraries) or [write an OSC script](https://github.com/XodeonLabsBE/ProjectXodeon/wiki/OSC-scripts) to combine several commands.

| OSL | What it does |
| --- | --- |
| `collections` | Split and join delimited text |
| `convert` | Convert temperatures and distances |
| `echo` | Return text with an optional prefix |
| `json` | Format and compact JSON |
| `math` | Calculate with numbers and constants |
| `random` | Pick an integer in a range |
| `system` | Show operating system and runtime information |
| `text` | Trim, reverse, count and change the case of text |
| `time` | Get UTC time and Unix timestamps |
| `validate` | Check text and numeric input |

`plugin.available` shows archives in the selected folder. `import math` loads a library for this session. Use `pimport math` in a fresh session to install it permanently. `plugin.list` lists permanent installations and can be empty on first launch.

If the list is empty, type `path` to check the selected folder. A saved path overrides the local `osl` folder. See [folder settings](ProjectXodeon/ProjectXodeon/fast_start.md#folder-settings).

For an existing installation, [download individual OSLs](ProjectXodeon/ProjectXodeon/osl) and place them in your configured OSL folder.

[OSL and OSC maker guide](ProjectXodeon/ProjectXodeon/README/OSL-OSC-MAKER-GUIDE.md) · [Report an issue](https://github.com/XodeonLabsBE/ProjectXodeon/issues)

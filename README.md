# Project Xodeon

Project Xodeon is a portable terminal for Windows 10 and 11 (x64). The Windows download includes the English terminal, ten OSL libraries with their runtimes, a sample OSC script and the guides. No separate Python installation is needed.

[![Download Project Xodeon for Windows](windows-button.png)](https://github.com/XodeonLabsBE/ProjectXodeon/releases/latest/download/ProjectXodeon-Windows-x64.zip)

[Download the Windows ZIP](https://github.com/XodeonLabsBE/ProjectXodeon/releases/latest/download/ProjectXodeon-Windows-x64.zip) · [Release notes](https://github.com/XodeonLabsBE/ProjectXodeon/releases/latest) · [Website](https://project.xodeonlabs.be/) · [Wiki](https://github.com/XodeonLabsBE/ProjectXodeon/wiki) · [Quick start](ProjectXodeon/ProjectXodeon/fast_start.md) · [Command reference](ProjectXodeon/ProjectXodeon/README/PROJECTXODEON-DOCUMENTATIE.md)

The English interface and all ten OSLs ship together starting with **v0.3.1**. If you have the older runner, extract the new package into a fresh folder.

## Run your first command

Extract the entire ZIP into a writable folder and open `ProjectXodeon.exe`. Keep `osl`, `osc` and `filesystem` next to it. Enter each line at the `ProjectXodeon>` prompt.

```text
osl.list
import echo
echo.echo text["Hello from Project Xodeon"]
```

The last command prints **Hello from Project Xodeon**. Type `help.echo` to see the loaded commands or `oscrun welcome` to run the included example.

## Included libraries

The table describes this Windows download. The terminal reads the configured OSL directory on every `osl.list`. Loading a package reads its own manifest and help, and commands run in that package’s runtime. Adding another compatible OSL requires no change to the terminal.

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

`osl.list` shows archives in the selected folder. `import math` loads a library for this session. Use `pimport math` in a fresh session to install it permanently. `plugin.list` lists permanent installations and can be empty on first launch.

If the list is empty, type `path` to check the selected folder. A saved path overrides the bundled `osl` folder. See [folder settings](ProjectXodeon/ProjectXodeon/fast_start.md#folder-settings).

For an existing installation, [download individual OSLs](ProjectXodeon/ProjectXodeon/osl) and place them in your configured OSL folder.

[OSL and OSC maker guide](ProjectXodeon/ProjectXodeon/README/OSL-OSC-MAKER-GUIDE.md) · [Report an issue](https://github.com/XodeonLabsBE/ProjectXodeon/issues)

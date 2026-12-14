# Project Xodeon v0.3.1

The Windows ZIP contains the English terminal, documentation and three empty folders. No libraries, scripts, tests or saved settings are included.

Extract **Project Xodeon v0.3.1** into a new writable folder and open **ProjectXodeon.exe**. Type `help` for built-in commands and `path` to see the selected folders. An empty `plugin.available` is expected on first launch.

| Folder | What to add |
| --- | --- |
| `osl/` | Trusted OSL library archives |
| `osc/` | Your OSC scripts |
| `filesystem/` | Data used by your libraries |

You can [download optional libraries](https://github.com/XodeonLabsBE/ProjectXodeon/tree/main/ProjectXodeon/ProjectXodeon/osl) separately. Save an archive in `osl/`, run `plugin.available` and use `import <name>` without the file extension. Only load packages you trust.

## Folder settings

Type `path` to see the current folders. A saved setting in `paths.json` takes precedence over a folder next to the executable. If the OSL list is empty, set the path to the folder containing the extracted `.osl` files. Replace the example paths with your own.

```text
path path_OSL path["C:/ProjectXodeon/osl"]
path path_OSC path["C:/ProjectXodeon/osc"]
path path_filesystem path["C:/ProjectXodeon/filesystem"]
```

The app creates missing directories. Using `path path_OSL path[]` disables the OSL path until you set it again.

OSLs contain executable code. Only load packages you trust.

[Overview](README/README.md) · [Project documentation](README/PROJECTXODEON-DOCUMENTATIE.md) · [Maker guide](README/OSL-OSC-MAKER-GUIDE.md)

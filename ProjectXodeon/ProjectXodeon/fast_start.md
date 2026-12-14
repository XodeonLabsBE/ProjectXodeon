# Project Xodeon quick start

Extract the entire Windows ZIP, open the extracted folder and double-click **ProjectXodeon.exe**. The first screen lists the available OSL libraries. Keep the executable and these folders together.

```text
ProjectXodeon/
├── ProjectXodeon.exe
├── filesystem/
├── osc/
│   └── welcome.osc
├── osl/                  10 library archives
├── README/
└── fast_start.md
```

## Try a library

At the prompt, type one command per line.

```text
osl.list
import math
help.math.add
math.add left[20] right[22]
```

The sum is 42. To run a script that uses several included libraries, type `oscrun welcome`. Type `help` for terminal commands and `exit` to close the terminal.

## Choose how to load a library

- `osl.list` lists the archives you can import. Listing a file does not run it.
- `import echo` loads the echo library until you exit. Try `echo.echo text["Hello"]`.
- `pimport text` installs the text library for future sessions. Use it before importing the same version temporarily.
- `plugin.list` shows permanent installations. An empty list is normal on first launch.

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

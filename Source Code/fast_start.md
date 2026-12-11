# ProjectXodeon Fast Start

## 1. Prepare the folders

For a packaged release, keep the executable and its three data folders together:

~~~text
ProjectXodeon/
├── ProjectXodeon.exe
├── filesystem/
├── osc/
└── osl/
~~~

Include the folders even if they are empty. ProjectXodeon selects these sibling folders automatically when they exist. They remain outside the EXE.

## 2. Start ProjectXodeon

- **Packaged release:** double-click <code>ProjectXodeon.exe</code>.
- **Source checkout:** from the source root, run <code>python intern/hoofdprogramma.py</code>.

## 3. Check and configure paths

At the <code>ProjectXodeon&gt;</code> prompt, run:

~~~text
help
path
~~~

To select other folders, enter their full paths:

~~~text
path path_OSL path["C:\\OSL"]
path path_OSC path["C:\\OSC"]
path path_filesystem path["C:\\ProjectXodeon data"]
~~~

The selected folders can be anywhere on the computer; missing folders are created. Changes are saved in <code>paths.json</code> beside the app and restored next time. Use <code>path path_OSL path[]</code> (or the other path names) to clear a selection. If a needed path is unset, the terminal reports <code>path_not_configured</code>.

## 4. Run libraries and scripts

- Put OSL archives (for example, <code>example.osl</code>) in the selected OSL folder, then run <code>import example</code> for this session or <code>pimport example</code> to install it permanently.
- Put OSC scripts (for example, <code>checks/basic.osc</code>) in the selected OSC folder, then run <code>oscrun checks/basic</code>.
- Run <code>help</code> to see available commands; use <code>exit</code> to close the terminal.

**Trust only OSL packages you trust.** OSLs are executable programs; ProjectXodeon does not sandbox them.

For full command details and limitations, see the [README](README.md) and [complete project documentation](PROJECTXODEON-DOCUMENTATIE.md).

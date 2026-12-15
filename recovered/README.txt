ProjectXodeon executable recovery

Source:
- original executable: ProjectXodeon_V0.3.1/ProjectXodeon_V0.3.1/ProjectXodeon.exe
- original SHA-256:
  023416064c0f3215a49d0ff1215ad69a6b268fb598cc67c899742557727199ad

Recovered artifacts:
- hoofdprogramma.pyc
  Exact Python 3.12 bytecode for the original application entry module.
- hoofdprogramma.decompiled.py
  A validated Python launcher that loads the exact recovered entry bytecode.
  This replaces the incomplete pycdc output, which could contain lossy or
  invalid Python 3.12 reconstruction.

The executable is a PyInstaller one-file bundle. The .pyc is recoverable
without a third-party "source" file, but it is not original source text:
comments, formatting, and variable names are not available.

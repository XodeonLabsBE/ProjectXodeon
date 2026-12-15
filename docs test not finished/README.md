# Project Xodeon Documentation

Project Xodeon is a Windows desktop application distribution with a scripting ecosystem built around two artifact types:

- **OSC scripts** (`.osc`) orchestrate library commands, assertions, dependencies, and parallel work.
- **OSL libraries** (`.osl`) package commands and a local runtime behind a versioned protocol.

This documentation describes the repository as distributed, including the downloadable executable, example OSC scripts, and example OSL packages.

## Documentation map

- [Getting started](getting-started.md)
- [Repository layout](repository-layout.md)
- [OSC script guide](osc-script-guide.md)
- [OSL library guide](osl-library-guide.md)
- [OSL command catalog](osl-command-catalog.md)
- [Validation and troubleshooting](troubleshooting.md)

## Quick start

1. Use Windows to run `ProjectXodeon_V0.3.1/ProjectXodeon_V0.3.1/ProjectXodeon.exe`.
2. Place custom OSC scripts in the application's OSC folder.
3. Place custom OSL package files in the application's OSL folder.
4. Start with the examples under `extra/extra_osc/extra_osc/`.
5. Use `requires` declarations to load library versions explicitly.

Example:

```text
requires echo@1.0.0

echo.echo text["Hello"]
expect.equals value["Hello"]
```

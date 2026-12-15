# Getting started

## Requirements

- A Windows environment is required for the distributed `.exe`.
- The executable is a 64-bit Windows console application.
- OSL packages include a bundled Windows Python runtime.
- OSC scripts and OSL packages are plain text or package files that can be stored in the application folders.

## Run Project Xodeon

Start the provided executable:

```text
ProjectXodeon_V0.3.1/ProjectXodeon_V0.3.1/ProjectXodeon.exe
```

The executable is the primary run target for this repository. The repository does not contain a separate build manifest or source-build toolchain, so use the supplied binary for normal execution.

## Run an example script

The repository includes five example OSC files:

| Script | Purpose |
|---|---|
| `greeting.osc` | Calls echo and text libraries |
| `temperature.osc` | Validates and converts temperatures |
| `batch.osc` | Demonstrates parallel calls and collected errors |
| `snapshot.osc` | Calls system, time, random, collections, and JSON libraries |
| `checks.osc` | Demonstrates successful assertions and expected errors |

Copy or open an example through the application's script workflow. Start with `greeting.osc` because it demonstrates the smallest dependency and assertion flow.

## Minimal script

```text
requires echo@1.0.0

echo.echo text["Hello"]
expect.equals value["Hello"]
```

The script declares one library dependency, invokes `echo`, and validates the terminal value.

## Next steps

- See [OSC script guide](osc-script-guide.md) for syntax and control flow.
- See [OSL library guide](osl-library-guide.md) for package conventions.
- See [OSL command catalog](osl-command-catalog.md) for available commands.

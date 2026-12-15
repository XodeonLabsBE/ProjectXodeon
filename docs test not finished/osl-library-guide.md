# OSL library guide

OSL is Project Xodeon's packaged library format. A library package exposes versioned commands and uses a protocol-compatible runtime.

## Package structure

Protocol 3 packages contain:

```text
manifest.json
help.json
src/main.py
runtime/python.exe
runtime/pythonw.exe
runtime/python312.dll
runtime/python3.dll
```

The package declares:

- protocol number
- library name
- library version
- capabilities
- runtime path
- entrypoint path
- command names and argument schemas

## Manifest fields

Representative manifest shape:

```json
{
  "protocol": 3,
  "library": "math",
  "version": "1.0.0",
  "capabilities": ["commands", "parallel"],
  "runtime": "runtime/python.exe",
  "entrypoint": "src/main.py",
  "commands": {}
}
```

### Protocol

Protocol `3` is the common protocol declared by the distributed OSL examples.

### Capabilities

The example packages declare `commands` and `parallel`. These indicate command execution and compatibility with parallel orchestration.

### Runtime

The package runtime is `runtime/python.exe`. The package may also contain a windowless executable and Python DLLs.

### Entrypoint

The entrypoint is `src/main.py`. This is the executable Python module for protocol communication.

## Help metadata

`help.json` describes library commands for users and tooling. Each command includes:

- a description
- argument names
- argument types
- required or optional status

Argument types used by the distributed packages include `string`, `integer`, and `number`.

## Runtime protocol

The representative entrypoint implementation follows a line-oriented JSON protocol:

1. Read one JSON request from standard input.
2. Send a `ready` message.
3. Send an `active` message.
4. Execute the requested command.
5. Send a `result` message with success, terminal output, data, and error fields.

A failed command normally returns:

```json
{
  "success": false,
  "terminal": null,
  "data": null,
  "error": {
    "code": "invalid_request",
    "message": "The command arguments or values are invalid."
  }
}
```

## Creating compatible packages

When adding a package, maintain:

- a unique library name
- an explicit semantic version
- a protocol 3 manifest
- documented command names and argument schemas
- JSON protocol responses
- deterministic handling of invalid input
- a bundled runtime or a runtime compatible with the package contract

Test every command directly and through an OSC script.

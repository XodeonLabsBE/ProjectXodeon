# Validation and troubleshooting

## Validate a script

Start with a small script and confirm each stage:

1. Declare every required library with an exact version.
2. Call one command.
3. Add an assertion for the returned value.
4. Add parallel work only after serial calls succeed.
5. Add expected-error assertions for known failures.

## Validate a library package

Confirm the package has:

- a `manifest.json`
- a `help.json`
- an entrypoint at the manifest's `entrypoint`
- a runtime at the manifest's `runtime`
- protocol `3`
- valid command and argument names

Use the manifest command names as the accepted names in OSC calls.

## Common issues

### Library cannot be found

- Verify the library name in `requires`.
- Verify the exact version.
- Verify the `.osl` package is in the application's OSL folder.

Example:

```text
requires echo@1.0.0
```

### Command is not recognized

- Check spelling and namespace.
- Compare the call with the catalog in [OSL command catalog](osl-command-catalog.md).
- Confirm the command name is present in the library manifest.

### Argument is rejected

- Required arguments must be supplied.
- Numeric commands need finite numbers.
- JSON commands require valid JSON text.
- Random integer ranges must be valid.

### Division fails

The `math.divide` command rejects a zero divisor. Correct the right-hand argument or add an expected-error assertion.

### JSON validation fails

`json.compact` and `json.pretty` reject malformed JSON. The expected error code is `invalid_request`.

### Parallel results are unavailable

Place `join` after all `parallel` declarations and before assertions on the labeled results.

### A parallel error is not collected

Use `on_error collect` when the script intentionally allows and collects batch failures. Use `expect.error code[...]` for a command-specific expected failure.

## Safe archive handling

Do not unpack a ZIP or other archive merely to inspect repository content. Use the extracted example files or the application's folders. When distributing changes, package known text artifacts through a reproducible build step rather than editing archive contents directly.

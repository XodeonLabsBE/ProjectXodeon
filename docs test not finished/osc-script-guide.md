# OSC script guide

OSC is the orchestration and assertion format used by Project Xodeon.

## Dependency declarations

Load a library by name and exact version:

```text
requires math@1.0.0
requires text@1.0.0
```

Every dependency used by a script should be declared before its command calls. A declaration without a version is not demonstrated by the repository examples.

## Command calls

Call a command using `library.command`, then pass named arguments:

```text
text.upper text["Project Xodeon"]
random.integer minimum[1] maximum[6]
convert.celsius_to_fahrenheit value[20]
```

Argument values use square brackets:

- `text["Hello"]` — string
- `value[20]` — number
- `minimum[1]` — integer
- `text[{"key":42}]` — JSON text

The bracket syntax is argument transport syntax, not shell quoting. Preserve quoted strings and JSON exactly as needed.

## Assertions

### Equality

```text
expect.equals value["Hello"]
expect.equals value[68.0]
```

### Containment

```text
expect.contains value[XODEON]
expect.contains value[green]
expect.contains value[42]
```

Containment checks that a value or rendered result contains the supplied text.

### Non-empty values

```text
expect.not_empty
```

### Expected errors

```text
json.compact text[invalid]
expect.error code[invalid_request]
```

An expected-error assertion associates the following command result with a specific error code.

## Parallel execution

`parallel` starts a labeled asynchronous operation:

```text
parallel sum = math.add left[20] right[22]
parallel word = text.reverse text[hello]
join
```

Use `join` to wait for parallel operations before assertions or subsequent work. Results are available by their labels:

```text
expect sum.equals value[42.0]
expect word.equals value[olleh]
```

## Error collection

Enable collection of errors for a parallel or batch section:

```text
on_error collect
```

This differs from `expect.error`, which validates an error produced by a specific command.

## Complete example

```text
requires system@1.0.0
requires time@1.0.0
requires random@1.0.0
requires collections@1.0.0
requires json@1.0.0

system.info
expect.not_empty

time.now
expect.not_empty

random.integer minimum[1] maximum[6]
expect.not_empty

collections.split text["red,green,blue"]
expect.contains value[green]

json.pretty text[{"key":42}]
expect.contains value[42]
```

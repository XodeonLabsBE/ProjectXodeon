# OSL test libraries · Project Xodeon v0.3.1

The [starter folder](https://github.com/XodeonLabsBE/ProjectXodeon/tree/main/Project%20Xodeon%20v0.3.1/osl) contains ten independent OSL packages. These are working libraries for learning and testing the runner. Each uses protocol v3, declares `commands` and `parallel` and has version `1.0.0`. The Windows ZIP ships without them.

For the ZIP, use the individual download links below. Put each archive directly in the active `osl/` directory. Keep the `.osl` extension. Use `plugin.available` to check discovery and `import <name>` to load a library temporarily. A library may also be loaded by a script with a matching `requires` declaration.

The tables describe all 26 commands declared by these packages. Arguments are required unless labelled optional. Use `help.<library>.<command>` to inspect the specific version loaded in your session. The input lines illustrate syntax.

## collections

[Download collections.osl](https://github.com/XodeonLabsBE/ProjectXodeon/raw/refs/heads/main/default%20osl%27s/collections.osl) · `import collections` · `help.collections`

| Command | Arguments | Purpose |
| --- | --- | --- |
| `collections.split` | `text` string, `delimiter` string (optional) | Split text using a delimiter and return the resulting items. |
| `collections.join` | `text` string, `delimiter` string (optional) | Trim and rejoin delimited items using the selected delimiter. |

```text
collections.split text["red,green,blue"]
collections.join text["red, green, blue"]
```

## convert

[Download convert.osl](https://github.com/XodeonLabsBE/ProjectXodeon/raw/refs/heads/main/default%20osl%27s/convert.osl) · `import convert` · `help.convert`

| Command | Arguments | Purpose |
| --- | --- | --- |
| `convert.celsius_to_fahrenheit` | `value` number | Convert Celsius to Fahrenheit. |
| `convert.fahrenheit_to_celsius` | `value` number | Convert Fahrenheit to Celsius. |
| `convert.kilometers_to_miles` | `value` number | Convert kilometers to miles. |
| `convert.miles_to_kilometers` | `value` number | Convert miles to kilometers. |

```text
convert.celsius_to_fahrenheit value[20]
convert.fahrenheit_to_celsius value[68]
convert.kilometers_to_miles value[10]
convert.miles_to_kilometers value[5]
```

## echo

[Download echo.osl](https://github.com/XodeonLabsBE/ProjectXodeon/raw/refs/heads/main/default%20osl%27s/echo.osl) · `import echo` · `help.echo`

| Command | Arguments | Purpose |
| --- | --- | --- |
| `echo.echo` | `text` string, `prefix` string (optional) | Return the supplied text, optionally with a prefix. |

```text
echo.echo text["Hello"]
```

## json

[Download json.osl](https://github.com/XodeonLabsBE/ProjectXodeon/raw/refs/heads/main/default%20osl%27s/json.osl) · `import json` · `help.json`

| Command | Arguments | Purpose |
| --- | --- | --- |
| `json.compact` | `text` string | Validate JSON and serialize it without extra whitespace. |
| `json.pretty` | `text` string | Validate JSON and format it with two-space indentation. |

```text
json.compact text[{"key":42}]
json.pretty text[{"key":42}]
```

## math

[Download math.osl](https://github.com/XodeonLabsBE/ProjectXodeon/raw/refs/heads/main/default%20osl%27s/math.osl) · `import math` · `help.math`

| Command | Arguments | Purpose |
| --- | --- | --- |
| `math.add` | `left` number, `right` number | Add two numbers. |
| `math.subtract` | `left` number, `right` number | Subtract the right number from the left. |
| `math.multiply` | `left` number, `right` number | Multiply two numbers. |
| `math.divide` | `left` number, `right` number | Divide the left number by the right. |
| `math.constants` | None | Return common mathematical constants. |

```text
math.add left[20] right[22]
math.subtract left[8] right[3]
math.multiply left[6] right[7]
math.divide left[21] right[3]
math.constants
```

## random

[Download random.osl](https://github.com/XodeonLabsBE/ProjectXodeon/raw/refs/heads/main/default%20osl%27s/random.osl) · `import random` · `help.random`

| Command | Arguments | Purpose |
| --- | --- | --- |
| `random.integer` | `minimum` integer, `maximum` integer | Return a random integer between the inclusive minimum and maximum. |

```text
random.integer minimum[1] maximum[6]
```

## system

[Download system.osl](https://github.com/XodeonLabsBE/ProjectXodeon/raw/refs/heads/main/default%20osl%27s/system.osl) · `import system` · `help.system`

| Command | Arguments | Purpose |
| --- | --- | --- |
| `system.info` | None | Return operating-system name, Python version, and machine architecture. |

```text
system.info
```

## text

[Download text.osl](https://github.com/XodeonLabsBE/ProjectXodeon/raw/refs/heads/main/default%20osl%27s/text.osl) · `import text` · `help.text`

| Command | Arguments | Purpose |
| --- | --- | --- |
| `text.upper` | `text` string | Convert text to uppercase. |
| `text.lower` | `text` string | Convert text to lowercase. |
| `text.trim` | `text` string | Remove whitespace from both ends of text. |
| `text.reverse` | `text` string | Reverse the supplied text. |
| `text.length` | `text` string | Return the number of Unicode code points in text. |

```text
text.upper text["Project Xodeon"]
text.lower text["ABC"]
text.trim text["  hello  "]
text.reverse text[hello]
text.length text[hello]
```

## time

[Download time.osl](https://github.com/XodeonLabsBE/ProjectXodeon/raw/refs/heads/main/default%20osl%27s/time.osl) · `import time` · `help.time`

| Command | Arguments | Purpose |
| --- | --- | --- |
| `time.now` | None | Return the current UTC time in ISO 8601 format. |
| `time.unix` | None | Return the current Unix timestamp in seconds. |

```text
time.now
time.unix
```

## validate

[Download validate.osl](https://github.com/XodeonLabsBE/ProjectXodeon/raw/refs/heads/main/default%20osl%27s/validate.osl) · `import validate` · `help.validate`

| Command | Arguments | Purpose |
| --- | --- | --- |
| `validate.nonempty` | `text` string | Check whether text contains non-whitespace characters. |
| `validate.integer` | `text` string | Check whether text is a signed base-10 integer. |
| `validate.number` | `text` string | Check whether text represents a finite number. |

```text
validate.nonempty text[ok]
validate.integer text[42]
validate.number text[3.5]
```

## Custom libraries and removal

- **Add** a trusted protocol v3 archive to the OSL folder. Its filename must match its manifest, using `<name>.osl` for a library named `<name>`. Enter `plugin.available`, then `import <name>`. Listing files does not execute them.
- **Replace** a temporary library by copying the new archive over the old file after the current command finishes. On the next command the runner checks the source path and file metadata and drops stale session copies. Run `import <name>` again to load the new version. Finish copying before importing.
- **Remove** an unwanted archive from `osl/`. A temporary import disappears on the next command. You can remove all ten starter files. The terminal does not reinstall them.
- **Permanent installations** have their own copy. Deleting the archive leaves that copy installed. Check `plugin.list`, disable the active version and remove it with `plugin.remove` if you also want to uninstall it.

Only load OSLs you trust. They contain executable code and run with your Windows account’s permissions. Read the dependencies of any OSC script before running it.

[Protocol specification](https://github.com/XodeonLabsBE/ProjectXodeon/blob/main/docs/README/OSL-OSC-MAKER-GUIDE.md) · [OSC test scripts](https://github.com/XodeonLabsBE/ProjectXodeon/blob/main/docs/OSC-SCRIPTS.md)

# OSC test scripts · Project Xodeon v0.3.1

The [OSC folder on main](https://github.com/XodeonLabsBE/ProjectXodeon/tree/main/Project%20Xodeon%20v0.3.1/osc) contains five runnable files. Start with `oscrun greeting`. Each script declares its exact dependencies. You do not need to type `import` first. The clean Windows ZIP contains none of these script files. To use one with the ZIP, copy it into `osc/` and place the listed v1.0.0 libraries in `osl/`.

| Run at the prompt | What it does | Required OSLs |
| --- | --- | --- |
| `oscrun greeting` | Print a greeting and convert text to uppercase | echo, text |
| `oscrun batch` | Add two numbers and reverse a word concurrently | math, text |
| `oscrun checks` | Distinguish normal output that looks like an error from a real JSON error | echo, json |
| `oscrun temperature` | Validate a number and convert Celsius to Fahrenheit and back | validate, convert |
| `oscrun snapshot` | Read system information and UTC time, roll a die, split a list and format JSON | system, time, random, collections, json |

## Using the files

At the Project Xodeon prompt, type one command from the first column. Use `path` to locate the active script and library directories. Each file requires exactly the package versions in its header. Dependencies are resolved for the run, so a separate permanent installation is unnecessary.

## greeting.osc

[View script](https://github.com/XodeonLabsBE/ProjectXodeon/blob/main/Project%20Xodeon%20v0.3.1/osc/greeting.osc) · `oscrun greeting`

Introduces sequential commands. It calls the echo library, checks the string, changes case through text and checks for a substring.

**Dependencies** `echo@1.0.0`, `text@1.0.0`

**Operations** `echo.echo`, `text.upper`

## batch.osc

[View script](https://github.com/XodeonLabsBE/ProjectXodeon/blob/main/Project%20Xodeon%20v0.3.1/osc/batch.osc) · `oscrun batch`

Assigns a calculation and a string operation to two task IDs. Both tasks are in one parallel batch. The join separates the batch from its assertions. The IDs keep the checks independent of completion order.

**Dependencies** `math@1.0.0`, `text@1.0.0`

**Operations** `math.add`, `text.reverse`

## checks.osc

[View script](https://github.com/XodeonLabsBE/ProjectXodeon/blob/main/Project%20Xodeon%20v0.3.1/osc/checks.osc) · `oscrun checks`

Contrasts a successful string that begins with an error-like prefix and a deliberate invalid JSON input. The first assertion compares text. The second checks the structured error code. Do not use this script as a JSON formatting workflow.

**Dependencies** `echo@1.0.0`, `json@1.0.0`

**Operations** `echo.echo`, `json.compact`

## temperature.osc

[View script](https://github.com/XodeonLabsBE/ProjectXodeon/blob/main/Project%20Xodeon%20v0.3.1/osc/temperature.osc) · `oscrun temperature`

Uses a text validation command before passing numeric inputs to two separate conversion commands. The values in these calls are explicit inputs. OSC does not pipe the preceding terminal text into the next call.

**Dependencies** `convert@1.0.0`, `validate@1.0.0`

**Operations** `validate.number`, `convert.celsius_to_fahrenheit`, `convert.fahrenheit_to_celsius`

## snapshot.osc

[View script](https://github.com/XodeonLabsBE/ProjectXodeon/blob/main/Project%20Xodeon%20v0.3.1/osc/snapshot.osc) · `oscrun snapshot`

Reads host details and UTC time, requests a random integer, splits a list and formats JSON. The non-empty assertions accommodate values that change between invocations. Review machine details before sharing output.

**Dependencies** `system@1.0.0`, `time@1.0.0`, `random@1.0.0`, `collections@1.0.0`, `json@1.0.0`

**Operations** `system.info`, `time.now`, `random.integer`, `collections.split`, `json.pretty`

## Editing or removing scripts

Save a copy under another filename before experimenting. Use UTF-8 with or without a BOM and preserve the `.osc` suffix. Keep declarations at the top and finish each adjacent parallel group with `join`. If you remove a library, check which scripts depend on it. Deleting a script leaves its libraries and any permanent installations intact.

[OSL test libraries](https://github.com/XodeonLabsBE/ProjectXodeon/blob/main/docs/OSL-LIBRARIES.md) · [Script grammar](https://github.com/XodeonLabsBE/ProjectXodeon/blob/main/docs/README/OSL-OSC-MAKER-GUIDE.md#osc-script-grammar)

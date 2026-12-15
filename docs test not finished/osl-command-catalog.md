# OSL command catalog

The distributed examples contain ten protocol 3 libraries.

## collections 1.0.0

| Command | Arguments | Description |
|---|---|---|
| `split` | `text` required, `delimiter` optional | Split text using a delimiter |
| `join` | `text` required, `delimiter` optional | Trim and rejoin delimited items |

## convert 1.0.0

| Command | Arguments | Description |
|---|---|---|
| `celsius_to_fahrenheit` | `value` required | Convert Celsius to Fahrenheit |
| `fahrenheit_to_celsius` | `value` required | Convert Fahrenheit to Celsius |
| `kilometers_to_miles` | `value` required | Convert kilometers to miles |
| `miles_to_kilometers` | `value` required | Convert miles to kilometers |

## echo 1.0.0

| Command | Arguments | Description |
|---|---|---|
| `echo` | `text` required, `prefix` optional | Return supplied text with an optional prefix |

## json 1.0.0

| Command | Arguments | Description |
|---|---|---|
| `compact` | `text` required | Validate JSON and remove extra whitespace |
| `pretty` | `text` required | Validate and format JSON with two-space indentation |

Invalid JSON is reported with `invalid_request`.

## math 1.0.0

| Command | Arguments | Description |
|---|---|---|
| `add` | `left`, `right` required | Add two finite numbers |
| `subtract` | `left`, `right` required | Subtract the right number |
| `multiply` | `left`, `right` required | Multiply two finite numbers |
| `divide` | `left`, `right` required | Divide the left number; right cannot be zero |
| `constants` | none | Return common mathematical constants |

## random 1.0.0

| Command | Arguments | Description |
|---|---|---|
| `integer` | `minimum`, `maximum` required | Return an integer in the inclusive range |

## system 1.0.0

| Command | Arguments | Description |
|---|---|---|
| `info` | none | Return operating-system name, Python version, and architecture |

## text 1.0.0

| Command | Arguments | Description |
|---|---|---|
| `upper` | `text` required | Convert text to uppercase |
| `lower` | `text` required | Convert text to lowercase |
| `trim` | `text` required | Remove leading and trailing whitespace |
| `reverse` | `text` required | Reverse the supplied text |
| `length` | `text` required | Return the Unicode code-point length |

## time 1.0.0

| Command | Arguments | Description |
|---|---|---|
| `now` | none | Return the current UTC time in ISO 8601 format |
| `unix` | none | Return the current Unix timestamp in seconds |

## validate 1.0.0

| Command | Arguments | Description |
|---|---|---|
| `nonempty` | `text` required | Check for non-whitespace text |
| `integer` | `text` required | Check for a signed base-10 integer |
| `number` | `text` required | Check for a finite numeric representation |

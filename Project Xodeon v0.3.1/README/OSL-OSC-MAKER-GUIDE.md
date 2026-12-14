# ProjectXodeon OSL and OSC Maker Guide

This guide explains how to prepare an OSL library and an OSC script for ProjectXodeon.

## 1. Terms and locations

- **OSL**: a ZIP archive ending in <code>.osl</code>. It provides commands.
- **OSC**: a UTF-8 text file ending in <code>.osc</code>. It runs commands and checks results.
- **Host**: <code>intern/hoofdprogramma.py</code>, which validates requests and starts OSL processes.
- **Library**: the name before the first dot in a command, such as <code>example</code> in <code>example.echo</code>.
- **Filesystem folder**: the selected user-data directory, passed to OSLs through <code>PROJECTXODEON_FILESYSTEM_DIR</code>. The old <code>PTP_FILESYSTEM_DIR</code> name remains available for compatibility.

ProjectXodeon uses the existing PTP v3 OSL protocol for package compatibility. It rejects v2 packages and does not convert them. Do not put example packages in a clean distribution.

**Trust warning:** OSL packages contain executable code. ProjectXodeon does not sandbox OSLs or verify their signatures. Only load packages from sources you trust.

In the packaged ZIP, place <code>filesystem/</code>, <code>osc/</code>, and <code>osl/</code> beside the EXE. The host detects and uses these sibling folders automatically, including when they are empty. If a folder is absent and has no saved setting, a command that needs it reports <code>path_not_configured</code>. Change folders using <code>path path_OSL path["..."]</code>, <code>path path_OSC path["..."]</code>, and <code>path path_filesystem path["..."]</code>. Use <code>path</code> to show selections. Use <code>path path_OSL path[]</code> (or another path name) to clear a selection. Overrides persist in <code>paths.json</code> beside the EXE. OSC paths may use relative subdirectories but must stay inside the selected OSC folder.

## 2. Build an OSL archive

A typical package contains:

~~~text
example-osl/
├── manifest.json
├── help.json
├── runtime/
│   └── python.exe
└── src/
    └── main.py
~~~

The manifest must name a runtime file inside the archive. The <code>entrypoint</code> field is optional. If present, it must point to a file inside the archive. Include files needed by the OSL on its target platform.

### Manifest example

~~~json
{
  "protocol": 3,
  "library": "example",
  "version": "1.0.0",
  "capabilities": ["commands"],
  "runtime": "runtime/python.exe",
  "entrypoint": "src/main.py",
  "commands": {
    "echo": {
      "arguments": {
        "text": {
          "type": "string",
          "required": true
        },
        "prefix": {
          "type": "string",
          "required": false
        }
      }
    }
  }
}
~~~

Rules:

- <code>protocol</code> must be the integer <code>3</code>.
- <code>library</code> must start with a lowercase letter and use only lowercase letters, digits, hyphens, or underscores.
- The archive name and manifest library must match, such as <code>example.osl</code> in the configured OSL folder and <code>"library": "example"</code>.
- <code>version</code> must be a safe version and directory name.
- <code>runtime</code> is required and relative. <code>entrypoint</code> is optional and relative.
- <code>commands</code> must contain at least one valid command.
- Argument types are <code>string</code>, <code>integer</code>, <code>number</code>, and <code>boolean</code>. Each argument declares a boolean <code>required</code> value.
- <code>capabilities</code> must be a non-empty list of unique values from <code>commands</code>, <code>compose</code>, and <code>parallel</code>.
- Optional dependencies use exact <code>library@version</code> names.

Example dependency:

~~~json
{
  "dependencies": ["helper@1.0.0"]
}
~~~

The host checks <code>compose</code> when an OSL sends a nested call. An OSC command used in a parallel task must declare the <code>parallel</code> capability. The host checks this before it starts any command from the script.

### Help metadata

The <code>help.json</code> library, version, command names, and argument schemas must match the manifest.

~~~json
{
  "library": "example",
  "version": "1.0.0",
  "commands": {
    "echo": {
      "description": "Returns the supplied text.",
      "arguments": {
        "text": {
          "type": "string",
          "required": true
        },
        "prefix": {
          "type": "string",
          "required": false
        }
      }
    }
  }
}
~~~

ProjectXodeon shows command descriptions and argument schemas with <code>help.example</code> and <code>help.example.echo</code>.

## 3. Implement the v3 process protocol

The host starts one process for each OSL command and sends one JSON request on standard input. The request includes the protocol number, request and task IDs, library, version, command, typed arguments, capabilities, command names, and composition data.

The OSL sends JSON lines to standard output in this order:

1. One <code>ready</code> message.
2. One or more <code>active</code> heartbeat messages.
3. One final <code>result</code> message.

Example ready message:

~~~json
{
  "type": "ready",
  "request_id": "request-id",
  "protocol": 3,
  "library": "example",
  "version": "1.0.0",
  "capabilities": ["commands"],
  "commands": ["echo"]
}
~~~

Heartbeat:

~~~json
{
  "type": "active",
  "request_id": "request-id"
}
~~~

Successful result:

~~~json
{
  "type": "result",
  "request_id": "request-id",
  "success": true,
  "terminal": "Hello",
  "data": {"text": "Hello"},
  "error": null
}
~~~

Failed result:

~~~json
{
  "type": "result",
  "request_id": "request-id",
  "success": false,
  "terminal": null,
  "data": null,
  "error": {
    "code": "example_error",
    "message": "The requested operation failed."
  }
}
~~~

The host compares the ready values with the manifest. Missing fields or mismatched values reject the handshake. Include all result fields. On failure, set <code>terminal</code> to null and provide string values for <code>error.code</code> and <code>error.message</code>.

Call <code>flush()</code> after each protocol line. Keep standard output for protocol messages only; write diagnostics to standard error. The host drains standard error but does not display its raw contents. Send heartbeats no more than two seconds apart. The host allows 10 seconds for startup, treats 8 seconds without a heartbeat as a timeout, and rejects protocol lines above 1,000,000 characters.

### Minimal Python entry point

~~~python
from __future__ import annotations

import json
import sys


def send(message: dict) -> None:
    sys.stdout.write(
        json.dumps(message, ensure_ascii=False, separators=(",", ":")) + "\n"
    )
    sys.stdout.flush()


request = json.loads(sys.stdin.readline())
request_id = request["request_id"]

send({
    "type": "ready",
    "request_id": request_id,
    "protocol": request["protocol"],
    "library": request["library"],
    "version": request["version"],
    "capabilities": request["capabilities"],
    "commands": request["commands"],
})
send({"type": "active", "request_id": request_id})

try:
    if request["command"] != "echo":
        raise ValueError("Unknown command")

    arguments = request["arguments"]
    text = arguments.get("prefix", "") + arguments["text"]
    send({
        "type": "result",
        "request_id": request_id,
        "success": True,
        "terminal": text,
        "data": {"text": text},
        "error": None,
    })
except Exception:
    send({
        "type": "result",
        "request_id": request_id,
        "success": False,
        "terminal": None,
        "data": None,
        "error": {
            "code": "example_error",
            "message": "The request could not be completed.",
        },
    })
~~~

Keep error messages useful. Do not include credentials, private paths, or personal data. Catch expected errors where possible and return stable error codes.

## 4. Compose OSL libraries

To call another library through the host, declare the <code>compose</code> capability and exact dependency:

~~~json
{
  "capabilities": ["commands", "compose"],
  "dependencies": ["helper@1.0.0"]
}
~~~

Send a host-managed <code>call</code> message:

~~~json
{
  "type": "call",
  "request_id": "request-id",
  "call_id": "nested-1",
  "library": "helper",
  "version": "1.0.0",
  "command": "echo",
  "arguments": {"text": "Nested call"}
}
~~~

The host validates the dependency, loaded version, command, and argument schema. It rejects circular calls and composition deeper than eight levels. Read the corresponding <code>call_result</code> using the same call ID. Do not start an arbitrary process through the host.

## 5. Package and install an OSL

From the folder containing <code>example-osl/</code>, create a ZIP from that directory’s contents and move it into a folder you choose for OSL archives:

~~~powershell
Compress-Archive -Path .\example-osl\* -DestinationPath .\example.zip
$oslDirectory = "C:\OSL"
New-Item -ItemType Directory -Force -Path $oslDirectory
Move-Item .\example.zip (Join-Path $oslDirectory "example.osl")
~~~

The archive filename and manifest library must match. Use relative paths inside the archive. Avoid machine-specific paths inside the archive.

If you chose a folder other than the sibling <code>osl/</code> folder, configure it first. Then start ProjectXodeon and try a temporary import:

~~~text
path path_OSL path["C:\\OSL"]
import example
help.example
help.example.echo
example.echo text["Hello"]
~~~

For permanent installation, use:

~~~text
pimport example
~~~

To run OSC scripts, put them in the sibling <code>osc/</code> folder or change <code>path_OSC</code>. The sibling <code>filesystem/</code> folder is passed to OSL processes through <code>PROJECTXODEON_FILESYSTEM_DIR</code> (and the compatibility alias <code>PTP_FILESYSTEM_DIR</code>), or change <code>path_filesystem</code> to use another data folder. Path overrides are saved in <code>paths.json</code> beside the EXE.

ProjectXodeon validates the ZIP, manifest, help metadata, paths, runtime, handshake and probe result. Permanent installation runs a real command. Choose a safe, repeatable command without external side effects.

An optional top-level `probe` object in `manifest.json` can select an existing `command` and provide an `arguments` object. Supply values as strings, just as you would at the terminal. The host validates them against that command’s argument schema. Invalid input or an unsuccessful runtime response stops installation.

Without a probe definition, the host prefers the first command with no required arguments. Otherwise it calls the first declared command with `false` for required booleans and `1` for other required types, converted through the usual argument parser. Specify a probe if your command needs a particular input format.

A failed handshake or a result with <code>success: false</code> stops installation and leaves the registry unchanged. A successful version is stored under <code>intern/osl-roots/&lt;library&gt;/&lt;version&gt;/</code> and recorded in <code>intern/installed-osls.json</code>.

## 6. Manage installed versions

Use these local plugin commands:

~~~text
plugin.list
plugin.inspect name[example]
plugin.enable name[example] version[1.0.0]
plugin.disable name[example]
plugin.remove name[example] version[1.0.0]
plugin.upgrade name[example]
~~~

<code>enable</code> activates an installed version. <code>disable</code> keeps its files and unloads it from the current host session. An enabled active version cannot be removed. <code>upgrade</code> selects the last version name in text sort order, not semantic version order. ProjectXodeon does not download plugins.

Permanent installs validate and probe in staging before using the platform lock for the final file and registry commit. Plugin registry changes use the same lock. Removal uses a transaction folder. If a removal is interrupted, startup restores the version when the registry still lists it, or completes removal when the registry no longer lists it. Use <code>plugin.enable</code> with an explicit version when version ordering matters.

## 7. Write an OSC script

Declare every library and exact version before commands. The script may use only declared dependencies. Missing libraries may be imported temporarily from the configured OSL folder and cleaned up after the script.

~~~text
# serial example
requires example@1.0.0
on_error collect

example.echo text[Hello OSC]
expect.contains value[Hello]
~~~

Blank lines and lines beginning with <code>#</code> are comments. OSC files must use UTF-8. <code>oscrun</code> accepts only relative paths inside the configured OSC folder.

Serial checks:

- <code>expect.equals value[text]</code> requires an exact match.
- <code>expect.contains value[text]</code> checks whether the result includes text.
- <code>expect.not_empty</code> checks for non-whitespace output.
- <code>expect.error code[error_code]</code> checks a command error.

A serial check applies to the immediately preceding command. A command error without a following <code>expect.*</code> check stops the script. Failed assertions are reported; the script may continue.

### Parallel tasks

Adjacent parallel lines make one batch. End the batch with <code>join</code>. Task IDs must be unique.

~~~text
requires example@1.0.0
on_error collect
parallel first = example.echo text[First]
parallel second = example.echo text[Second]
join
expect first.equals value[First]
expect second.contains value[Second]
~~~

<code>on_error collect</code> is the default and reports task results and errors. <code>on_error stop</code> attempts to cancel other futures after the first task error. Tasks already running may finish before the executor closes; this does not guarantee immediate cancellation.

Before execution, ProjectXodeon checks every dependency, command, argument, and required capability in the script. If any parallel target lacks <code>parallel</code>, ProjectXodeon rejects the whole script before it starts a serial command or task.

After <code>join</code>, task checks use <code>expect task_id.equals</code>, <code>contains</code>, <code>not_empty</code>, or <code>error</code>.

## 8. Portable storage and safe packages

Use <code>PROJECTXODEON_FILESYSTEM_DIR</code> to find the selected filesystem folder. <code>PTP_FILESYSTEM_DIR</code> is also set for compatibility with existing OSLs. Do not hardcode a machine-specific location. These variables only pass a path; they are not a sandbox. An OSL can access other files and start processes using the permissions of the account running ProjectXodeon.

The host rejects unsafe archive paths, duplicate and case-colliding paths, encrypted entries, and unsupported special files. It limits archives to 100 MB and 2,000 entries. These checks protect extraction; they do not prove an OSL program is safe.

## 9. Common errors

- <code>v2_manifest</code>: the package does not use protocol 3; no automatic migration exists.
- <code>invalid_handshake</code>: the <code>ready</code> message does not match the manifest.
- <code>invalid_capabilities</code>: the list is empty, unknown, or duplicated.
- <code>undeclared_dependency</code>: an OSC uses a library without a <code>requires</code> line.
- <code>dependency_version_mismatch</code>: the loaded version differs from the required version.
- <code>invalid_osc_path</code>: the script path is absolute or escapes the configured OSC folder.
- <code>pimport_probe_failed</code>: the probe returned failure; installation did not proceed.
- <code>startup_timeout</code> or <code>heartbeat_timeout</code>: the OSL exceeded host time limits.

## 10. Author checklist

- Manifest uses protocol 3 and a safe version.
- Archive filename matches the library name.
- Runtime exists inside the archive; the optional entrypoint exists if declared.
- Capabilities and dependencies are valid and unique.
- Help metadata matches the manifest.
- Ready message matches the manifest.
- Standard output contains JSON protocol lines only.
- Each request sends heartbeats and one final result.
- Error results use <code>success: false</code> and a stable error code.
- Probe command is safe to run.
- OSC dependencies and versions are exact.
- Parallel batches use unique task IDs and end with <code>join</code>.
- No machine-specific paths, credentials, or personal data are included.
- OSL and OSC files are placed in the correct folders.

The host entry point for an executable package is <code>intern/hoofdprogramma.py</code>. The development staging folder includes a Windows x64 release builder that runs a startup smoke test and ZIP integrity check. For build instructions and known packaging gaps, see the [README](README.md) and [roadmap](ROADMAP.md). For the full protocol and host behavior, see the [ProjectXodeon documentation](PROJECTXODEON-DOCUMENTATIE.md).

# PTP v3 Roadmap

This file separates current source behavior from work that remains. “Implemented” describes code that exists; it does not mean the current working copy was just tested.

## Implemented in the host

- PTP v3 manifest validation and handshake matching.
- Temporary <code>import</code> and permanent <code>pimport</code> flows.
- Probe failure handling before installation and registry update.
- Per-library version registry, enable/disable, and removal commands.
- A platform lock for permanent-install commits and registry changes, with atomic registry writes.
- Removal transactions that restore a version when the registry still lists it, or complete removal after the registry no longer lists it.
- Host-managed OSL composition with dependency, cycle, and depth checks.
- OSC preflight for dependencies, arguments, and capabilities before any script command runs.
- Parallel OSC task batches gated by the target OSL's declared <code>parallel</code> capability.
- Portable filesystem path handoff through <code>PTP_FILESYSTEM_DIR</code>.
- Process timeouts and child-process cleanup, including Windows Job Objects.
- Startup cleanup for known PTP staging directories and temporary registry files.

## Known gaps

1. **Live session refresh.** Registry changes read the latest registry while holding the platform lock, so concurrent writes preserve each other. Libraries already loaded into another running terminal are not automatically enabled or disabled in that session.
2. **Recovery scope.** Startup recovers recorded interrupted removals and cleans recognized stale staging data. It does not repair arbitrary registry corruption, manual changes, or every power-loss scenario.
3. **Version ordering.** <code>plugin.upgrade</code> sorts version names as text rather than semantic versions. Use <code>plugin.enable</code> with an explicit version when the selected version matters.
4. **Trust and resource limits.** OSL packages are executable code. The platform has no signature verification, general sandbox, or resource quota.
5. **Portable runtime scope.** The bundled Python runtime is for Windows. OSL packages may need a runtime suitable for each target platform.

## Current workspace state

The <code>osl/</code> and <code>osc/</code> folders are empty. The <code>filesystem/</code> folder is also empty, so the clean package starts without user data.

## Verification status

The detailed test report and test sources stay in the development workspace and are excluded from the release archive. Linux testing could not run in the current environment because no usable Linux distribution is available. The archive preserves the empty input and storage folders and excludes cache and session artifacts.

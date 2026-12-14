# ProjectXodeon Roadmap

This file separates current source behavior from work that remains. “Implemented” describes code that exists; it does not mean the current working copy was just tested.

## Implemented in the host

- ProjectXodeon v3 manifest validation and handshake matching, using the existing PTP v3 OSL protocol.
- Temporary <code>import</code> and permanent <code>pimport</code> flows.
- Probe failure handling before installation and registry update.
- Per-library version registry, enable/disable, and removal commands.
- A platform lock for permanent-install commits and registry changes, with atomic registry writes.
- Removal transactions that restore a version when the registry still lists it, or complete removal after the registry no longer lists it.
- Host-managed OSL composition with dependency, cycle, and depth checks.
- OSC preflight for dependencies, arguments, and capabilities before any script command runs.
- Parallel OSC task batches gated by the target OSL's declared <code>parallel</code> capability.
- Filesystem path handoff through <code>PROJECTXODEON_FILESYSTEM_DIR</code>, with <code>PTP_FILESYSTEM_DIR</code> retained for OSL compatibility.
- Process timeouts and child-process cleanup, including Windows Job Objects.
- Startup cleanup for known ProjectXodeon staging directories and temporary registry files.

## Known gaps

1. **Live session refresh.** Registry changes read the latest registry while holding the platform lock, so concurrent writes preserve each other. Libraries already loaded into another running terminal are not automatically enabled or disabled in that session.
2. **Recovery scope.** Startup recovers recorded interrupted removals and cleans recognized stale staging data. It does not repair arbitrary registry corruption, manual changes, or every power-loss scenario.
3. **Version ordering.** <code>plugin.upgrade</code> sorts version names as text rather than semantic versions. Use <code>plugin.enable</code> with an explicit version when the selected version matters.
4. **Trust and resource limits.** OSL packages are executable code. The platform has no signature verification, general sandbox, or resource quota.
5. **Portable runtime scope.** The packaged host targets Windows x64. OSL packages may need a runtime suitable for each target platform.
6. **Executable packaging.** The development staging folder has a Windows x64 PyInstaller and ZIP builder with startup and archive checks. The ZIP places the EXE beside <code>filesystem/</code>, <code>osc/</code>, and <code>osl/</code>; the frozen app requires write access beside the executable for <code>paths.json</code> and <code>intern/</code> application data. Code signing and validation on each intended Windows configuration remain future work.

## Current workspace state

ProjectXodeon automatically uses sibling <code>filesystem/</code>, <code>osc/</code>, and <code>osl/</code> folders when present. Users can change these paths with the <code>path</code> command; overrides are saved in <code>paths.json</code> beside the app. If a folder is absent and has no saved setting, operations that need it report <code>path_not_configured</code>.

## Verification status

The detailed test report and test sources stay in the development workspace and are excluded from the release archive. The release builder excludes development caches and session artifacts. Build the Windows executable on Windows x64; Linux source checks do not validate the Windows binary.

# Repository layout

## Application distribution

```text
ProjectXodeon_V0.3.1/
  ProjectXodeon_V0.3.1/
    ProjectXodeon.exe
    folders/
      filesystem/
      osc/
      osl/
    paths.json
```

The distribution includes the executable and dedicated folders for filesystem, OSC, and OSL content.

## Example OSC scripts

```text
extra/
  extra_osc/
    extra_osc/
      batch.osc
      checks.osc
      greeting.osc
      snapshot.osc
      temperature.osc
```

OSC scripts are extension files (`.osc`) containing declarations, command calls, and assertions.

## Example OSL libraries

```text
extra/
  extra_osl/
    extra_osl/
      collections.osl
      convert.osl
      echo.osl
      json.osl
      math.osl
      random.osl
      system.osl
      text.osl
      time.osl
      validate.osl
```

Each `.osl` file is a library package. The package format is protocol 3 and identifies a library, version, runtime, entrypoint, capabilities, and commands.

## Support files

- `.gitignore` contains repository source-directory exclusions.
- `.gitattributes` records Git LFS and line-ending attributes.
- `windows-button.png` contains the Windows download artwork.
- `extra_osc/extra_osc.zip` and `extra_osl/extra_osl.zip` are prebuilt archive distributions of the example material.

Do not unpack archives solely to inspect or modify repository content. Work from the extracted example files already present beside the archive where available.

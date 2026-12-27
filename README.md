# changeloggen

A zero-config Conventional Commits changelog generator written in [Blood](https://github.com/anomalyco/blood).

## Usage

From the repository root, run:

```sh
blood run
```

The generator reads non-merge commit subjects with Git and writes `CHANGELOG.md` at the repository root. It needs no configuration file or third-party Blood packages.

Optional arguments match the original generator:

```sh
blood run -- --output changelog/custom.md
blood run -- --tag-from v1.2.3 --tag-to v2.0.0
```

Relative output paths are resolved from the repository root; absolute paths are used as-is.

Conventional commit types are grouped into Features, Bug Fixes, Performance, Documentation, Tests, Other Changes, Styles, Refactoring, CI / Automation, Build, and Reverts. Scopes are retained, and non-conventional or unknown-type commits are listed under Other.

## Development

```sh
blood check
blood lint
blood test --engine vm
```

Blood is pre-alpha; see the [Blood repository](https://github.com/anomalyco/blood) for toolchain requirements.

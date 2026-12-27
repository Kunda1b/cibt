# changeloggen

A zero-config Conventional Commits changelog generator written in [Blood](https://github.com/anomalyco/blood).

## Usage

From the repository root, run:

```sh
blood run
```

The generator reads full non-merge commit messages with Git and writes `CHANGELOG.md` at the repository root. It needs no user configuration file or third-party Blood packages. The project pins Blood 0.0.25 for reproducible builds.

```sh
blood run -- --output changelog/custom.md
blood run -- --tag-from v1.2.3 --tag-to v2.0.0
blood run -- --help
```

- `--output PATH` writes to `PATH`; relative paths start at the repository root, and missing parent directories are created.
- `--tag-from TAG` includes commits after `TAG`.
- `--tag-to TAG` includes commits through `TAG` and uses that tag as the release label.
- Without an explicit upper tag, an exact tag on `HEAD` supplies the release label; otherwise the section is `Unreleased`.
- Release dates come from the latest included commit. Empty repositories produce an undated `Unreleased` section.

Invalid options and missing values exit with status 2. Git and filesystem failures exit with status 1 and print the underlying error when Git provides one. Output is written atomically.

## Changelog format

Full commit messages are read with a NUL delimiter, so bodies and footers are not mistaken for separate commits. Non-conventional commit bodies and breaking footer text are included in the output. Conventional commit types are grouped into Features, Bug Fixes, Performance, Documentation, Tests, Other Changes, Styles, Refactoring, CI / Automation, Build, and Reverts. Scopes are retained.

Breaking markers (`!` before the colon) and `BREAKING CHANGE` / `BREAKING-CHANGE` footers add a Breaking Changes section with the footer text. Non-conventional commits and unknown types are listed under Other, including their bodies.

## Development

Install Blood 0.0.25 and Clang 16 or newer, then run:

```sh
blood check
blood lint
blood test --engine native
blood build -o /tmp/changeloggen
tests/integration.sh /tmp/changeloggen
```

The integration suite creates temporary Git repositories and covers tagged releases, tag ranges, breaking footers, commit bodies, nested output paths, CLI errors, help, and empty repositories. The GitHub Actions workflow runs the same checks with a checksum-verified Blood toolchain.

Blood is pre-alpha; see the [Blood repository](https://github.com/anomalyco/blood) for toolchain requirements and stability warnings.

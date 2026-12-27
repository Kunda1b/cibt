# cibt

A zero-config Conventional Commits changelog generator written in [Blood](https://github.com/anomalyco/blood).

## Usage

From the repository root, run:

```sh
blood run
```

The generator reads full commit messages with Git (excluding merge commits by default) and writes `CHANGELOG.md` at the repository root. It needs no user configuration file or third-party Blood packages. The project pins Blood 0.0.25 for reproducible builds.

```sh
blood run -- --output changelog/custom.md
blood run -- --tag-from v1.2.3 --tag-to v2.0.0
blood run -- --ref main --author Ada --since 2024-01-01 --merges
blood run -- --help
```

- `--output PATH` writes to `PATH`; relative paths start at the repository root, and missing parent directories are created.
- `--tag-from TAG` includes commits after `TAG`.
- `--tag-to TAG` includes commits through `TAG` and uses that tag as the release label.
- `--ref REF` starts from a branch, tag, or revision instead of `HEAD`; it can be combined with `--tag-from`.
- `--author TEXT`, `--since DATE`, and `--until DATE` filter the included commits. `--merges` includes merge commits instead of excluding them.
- Without an explicit upper tag, an exact tag on the selected revision supplies the release label; otherwise the section is `Unreleased`.
- Local release dates come from the latest included commit. Empty repositories produce an undated `Unreleased` section; GitHub-sourced sections are undated.

Invalid options and missing values exit with status 2. Git and filesystem failures exit with status 1 and print the underlying error when Git provides one. Output is written atomically.

## GitHub mode

GitHub mode is opt-in and requires the [`gh` CLI](https://cli.github.com/) with an authenticated session (`gh auth login`). It uses `gh api`, including `--paginate` for commit lists, so no API token needs to be stored in the project.

```sh
blood run -- --github-repo owner/repo
blood run -- --github-repo owner/repo --github-ref main
blood run -- --github-repo owner/repo --github-pr 123
blood run -- --github-repo owner/repo --github-issue 45
```

- `--github-repo OWNER/REPO` reads commits from GitHub. `--github-ref` selects a branch, tag, or SHA; without it, GitHub uses the repository default branch.
- `--github-pr NUMBER` reads one pull request, and `--github-issue NUMBER` reads one issue. Choose only one of these selectors.
- GitHub mode cannot be combined with local Git filters or tag ranges. Relative output paths are resolved from the current directory rather than a local repository root.
- Merge commits are excluded by default in both modes; `--merges` includes them for local and GitHub commits.
- GitHub commits, pull requests, and issues are normalized into the same changelog model as local commits.

## Changelog format

Full commit messages are read with a NUL delimiter, so bodies and footers are not mistaken for separate commits. Non-conventional commit bodies and breaking footer text are included in the output. Conventional commit types are grouped into Features, Bug Fixes, Performance, Documentation, Tests, Other Changes, Styles, Refactoring, CI / Automation, Build, and Reverts. Scopes are retained.

Breaking markers (`!` before the colon) and `BREAKING CHANGE` / `BREAKING-CHANGE` footers add a Breaking Changes section with the footer text. Non-conventional commits and unknown types are listed under Other, including their bodies.

## Development

Install Blood 0.0.25 and Clang 16 or newer, then run:

```sh
blood check
blood lint
blood test --engine native
blood build -o /tmp/cibt
tests/integration.sh /tmp/cibt
tests/github_integration.sh /tmp/cibt
```

The integration suites create temporary Git repositories and fake `gh api` responses. They cover tagged releases, refs and filters, tag ranges, breaking footers, commit bodies, nested output paths, CLI errors, help, empty repositories, GitHub commits, pull requests, issues, pagination, and API failures. The GitHub Actions workflow runs the same checks with a checksum-verified Blood toolchain.

Blood is pre-alpha; see the [Blood repository](https://github.com/anomalyco/blood) for toolchain requirements and stability warnings.

#!/usr/bin/env bash
set -euo pipefail

input=${1:?usage: tests/integration.sh /path/to/cibt}
binary="$(cd "$(dirname "$input")" && pwd)/$(basename "$input")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
repo="$tmp/repo"
mkdir -p "$repo"
git init -q "$repo"
git -C "$repo" config user.name 'Changelog Test'
git -C "$repo" config user.email 'changelog@example.com'

commit() {
    local date=$1
    shift
    GIT_AUTHOR_DATE="$date" GIT_COMMITTER_DATE="$date" git -C "$repo" commit --allow-empty -q "$@"
}

commit '2024-01-02T12:00:00Z' -m 'feat: add API'
git -C "$repo" tag v1.0.0
(
    cd "$repo"
    "$binary" --output "$tmp/tagged-head.md"
)
grep -q '## \[1.0.0\] - 2024-01-02' "$tmp/tagged-head.md"
commit '2024-02-03T12:00:00Z' -m 'fix(core): fix bug' -m 'Detailed explanation.' -m 'BREAKING CHANGE: old API removed'
git -C "$repo" tag v1.1.0
commit '2024-03-04T12:00:00Z' -m 'not conventional' -m 'Body remains visible.'

(
    cd "$repo"
    "$binary" --tag-to v1.0.0 --output releases/v1.0.0.md
)
release="$repo/releases/v1.0.0.md"
grep -q '## \[1.0.0\] - 2024-01-02' "$release"
grep -q -- '- add API' "$release"
! grep -q -- '- (core): fix bug' "$release"

(
    cd "$repo"
    "$binary" --tag-from v1.0.0 --tag-to v1.1.0 --output "$tmp/range.md"
)
grep -q '## \[1.1.0\] - 2024-02-03' "$tmp/range.md"
grep -q -- '- (core): fix bug' "$tmp/range.md"
grep -q '### Breaking Changes' "$tmp/range.md"
grep -q 'old API removed' "$tmp/range.md"
! grep -q -- '- add API' "$tmp/range.md"

(
    cd "$repo"
    "$binary" --ref v1.0.0 --output "$tmp/ref.md"
)
grep -q '## \[1.0.0\] - 2024-01-02' "$tmp/ref.md"
grep -q -- '- add API' "$tmp/ref.md"
! grep -q -- '- (core): fix bug' "$tmp/ref.md"

(
    cd "$repo"
    "$binary" --since 2024-02-01 --until 2024-02-28 --output "$tmp/filtered.md"
)
grep -q '## \[Unreleased\] - 2024-02-03' "$tmp/filtered.md"
grep -q -- '- (core): fix bug' "$tmp/filtered.md"
! grep -q -- '- add API' "$tmp/filtered.md"

(
    cd "$repo"
    "$binary" --author Nobody --output "$tmp/author.md"
)
! grep -q -- '- add API' "$tmp/author.md"
! grep -q -- '- (core): fix bug' "$tmp/author.md"

printf 'stale content\n' > "$tmp/current.md"
(
    cd "$repo"
    "$binary" --output "$tmp/current.md"
)
! grep -q 'stale content' "$tmp/current.md"
grep -q '## \[Unreleased\] - 2024-03-04' "$tmp/current.md"
grep -q 'Body remains visible.' "$tmp/current.md"

"$binary" --help | grep -q 'Usage: cibt'
if "$binary" --unknown >"$tmp/unknown.out" 2>&1; then
    echo 'unknown option unexpectedly succeeded' >&2
    exit 1
else
    status=$?
fi
test "$status" -eq 2
grep -q 'unknown argument' "$tmp/unknown.out"
if "$binary" --output >"$tmp/missing.out" 2>&1; then
    echo 'missing option value unexpectedly succeeded' >&2
    exit 1
else
    status=$?
fi
test "$status" -eq 2
grep -q 'requires a value' "$tmp/missing.out"

empty="$tmp/empty"
git init -q "$empty"
(
    cd "$empty"
    "$binary" --output empty.md
)
grep -q '## \[Unreleased\]' "$empty/empty.md"

printf 'integration tests passed\n'

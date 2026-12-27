#!/usr/bin/env bash
set -euo pipefail

input=${1:?usage: tests/github_integration.sh /path/to/cibt}
binary="$(cd "$(dirname "$input")" && pwd)/$(basename "$input")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
fake="$tmp/bin"
mkdir -p "$fake"
export GH_LOG="$tmp/gh.log"

cat > "$fake/gh" <<'EOF'
#!/usr/bin/env bash
printf '%s\n' "$*" >> "$GH_LOG"
if [[ ${FAKE_GH_FAIL:-0} == 1 ]]; then
    printf 'authentication required\n' >&2
    exit 1
fi
if [[ ${FAKE_GH_INVALID:-0} == 1 ]]; then
    printf '{invalid json'
    exit 0
fi
case "$*" in
    *'/pulls/'*)
        printf '%s' '{"title":"feat: pull request","body":"PR body"}'
        ;;
    *'/issues/'*)
        printf '%s' '{"title":"not conventional","body":"Issue body"}'
        ;;
    *'/commits?'*)
        printf '%s' '[{"commit":{"message":"feat: github feature"},"parents":[]},{"commit":{"message":"fix: github fix"},"parents":[]},{"commit":{"message":"merge: github merge"},"parents":[{"sha":"a"},{"sha":"b"}]}]'
        ;;
    *)
        printf 'unexpected gh args: %s\n' "$*" >&2
        exit 2
        ;;
esac
EOF
chmod +x "$fake/gh"
export PATH="$fake:$PATH"

"$binary" --github-repo owner/repo --output "$tmp/commits.md"
grep -q -- '- github feature' "$tmp/commits.md"
grep -q -- '- github fix' "$tmp/commits.md"
grep -q -- '--paginate' "$GH_LOG"
grep -q 'repos/owner/repo/commits?per_page=100' "$GH_LOG"
! grep -q 'github merge' "$tmp/commits.md"
"$binary" --github-repo owner/repo --merges --output "$tmp/merges.md"
grep -q 'github merge' "$tmp/merges.md"

: > "$GH_LOG"
"$binary" --github-repo owner/repo --github-ref main --output "$tmp/ref.md"
grep -q 'repos/owner/repo/commits?per_page=100' "$GH_LOG"
grep -q -- '--raw-field sha=main' "$GH_LOG"

"$binary" --github-repo owner/repo --github-pr 42 --output "$tmp/pr.md"
grep -q -- '- pull request' "$tmp/pr.md"
grep -q 'repos/owner/repo/pulls/42' "$GH_LOG"

"$binary" --github-repo owner/repo --github-issue 7 --output "$tmp/issue.md"
grep -q '### Other' "$tmp/issue.md"
grep -q 'Issue body' "$tmp/issue.md"
grep -q 'repos/owner/repo/issues/7' "$GH_LOG"

(
    cd "$tmp"
    "$binary" --github-repo owner/repo --output nested/github.md
)
test -f "$tmp/nested/github.md"

if FAKE_GH_FAIL=1 "$binary" --github-repo owner/repo --output "$tmp/fail.md" >"$tmp/fail.out" 2>&1; then
    echo 'GitHub failure unexpectedly succeeded' >&2
    exit 1
else
    status=$?
fi
test "$status" -eq 1
grep -q 'authentication required' "$tmp/fail.out"

if FAKE_GH_INVALID=1 "$binary" --github-repo owner/repo --output "$tmp/invalid.md" >"$tmp/invalid.out" 2>&1; then
    echo 'invalid JSON unexpectedly succeeded' >&2
    exit 1
else
    status=$?
fi
test "$status" -eq 1
grep -q 'invalid GitHub commits response' "$tmp/invalid.out"

printf 'GitHub integration tests passed\n'

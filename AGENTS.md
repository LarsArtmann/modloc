# modloc AGENTS.md

modloc counts lines of code per **logical module** (the nearest `go.mod` or
`Cargo.toml`), not per repository. Go CLI on cmdguard v5 and go-output,
built and checked with BuildFlow. `go.mod` has the dependency set and
`STACK.md` the reason for each; `FEATURES.md` the inventory.

## Remotes

Forgejo-canonical (fleet pattern): `origin` =
`forgejo@evo-x2.home.lan:lars/modloc.git`, `github` =
`git@github.com:LarsArtmann/modloc.git` is a PUBLIC Forgejo push mirror.
Push to `origin` first; the mirror follows.

CI therefore lives in `.forgejo/workflows/ci.yml` (runner label `native`),
never in `.github/workflows/`: the token of the mirror has no `workflow`
scope (SystemNix, `platforms/nixos/system/configuration.nix`, the entry for
`modloc`), so a commit that adds a workflow file there is refused by GitHub
and the mirror stalls.

CI is hermetic Nix (`nix develop`, `nix flake check`) and does not run
BuildFlow: BuildFlow is private on GitHub and the runner has no token for
it. Its full gate is the local loop before a push.

## Commands

```bash
go build ./...    # build
go test ./...     # behavior specs (Ginkgo); specs needing scc skip without it
buildflow         # the quality gate: lint, format, tests, repairs
nix build         # hermetic build; the package wraps scc onto its PATH
nix flake check   # package, specs with the real scc, both Nix modules, STACK.md
                  # drift, secrets, the wrapped binary, format; x86_64-linux only
                  # (add --all-systems --no-build to evaluate aarch64-linux)
nix run . -- -l rust ~/projects/collector-utils
```

Nix sees only git-tracked files (`src = lib.fileset.gitTracked ./.`):
`git add` a new file before `nix build` or `nix flake check`, or the flake
silently builds without it.

The repo gates BuildFlow does not own: `bash scripts/test-count.sh` (the
spec count in `FEATURES.md`), `bash scripts/coverage-floor.sh` (80 %) and
`bash tests/negative/run.sh`, the bite-proof: every case breaks one contract
in a copy of the tree and requires the matching spec or check to fail
(`SLOW=1` adds the cases that build the package, `KEEP=1` keeps the logs).
CI runs the first two; the harness is local only.

- Plain `buildflow` is the canonical gate (`--dry-run --verbose` first); never overlap two
  full BuildFlow runs (SQLITE_BUSY on every checkpoint).

## Architecture map

| Package           | Owns                                                                                              |
| ----------------- | ------------------------------------------------------------------------------------------------- |
| `cmd/modloc`      | the entry point and the two stamps the linker sets (`version`, `commit`)                          |
| `internal/loc`    | the domain: what a logical module is, how files are attributed, `Scan`. Depends on nothing        |
| `internal/scc`    | runs the `scc` binary and reads its JSON. The only place that knows `scc`                         |
| `internal/render` | the six output formats (seven `--format` values with `auto`). The only place that knows go-output |
| `internal/cli`    | cmdguard wiring, path validation, notices, exit codes. Composes the three above                   |

A change to how files are attributed belongs in `internal/loc`, a change to a
flag or an exit code in `internal/cli`, a change to a format in
`internal/render`. `internal/cli` has no business logic of its own.

## Invariants (deliberate, do not "fix")

- **The TSV contract.** `repo\tmodule\tfiles\tcode\tcomment\tblank\tlines`,
  one header for every repository, one row per module, nothing after the
  rows. `internal/cli/testdata/parity/` holds what the bash `modloc` printed
  for five fixtures; the built binary must reproduce it byte for byte. A new
  feature may add formats; it never changes TSV or the exit codes (`0` ok,
  `1` a path or the count failed, `2` the command line is wrong).
- **`scc` is a process, never a library.** Its module pulls json-iterator and
  zerolog (both banned by how-to-golang) and its package-global API is under
  change. Running the binary keeps language coverage on the nixpkgs channel.
  The JSON shape modloc decodes is pinned by `internal/scc/testdata/by-file.json`,
  real `scc` 4.1.0 output; `modloc doctor` prints the version that runs.
- **Every path is checked before anything is printed**, and no path means the
  current directory: a bare `modloc` is the common invocation, and the first
  live run of the bash predecessor printed a bare header and exited 0.
- **stdout is the report and nothing else.** Notices go to stderr: an empty
  scan (with the command that finds the other language) and every directory
  that was skipped.
- **Root-module strays are not `OTHER`.** A file with no marker above it is
  `OTHER` only when the repository root is not a module; otherwise it is the
  root module `.`.
- **The unreadable-directory notice is not byte-equal to the bash one.** Go
  names each skipped directory ("skipped 1 unreadable directory under 'x':
  secret"); the bash line said only that some were skipped.
- **Markdown numbers are aligned by markers** (`---:`), table numbers by
  padding: go-output's terminal table exposes no alignment.

## Tool findings that are deliberate non-fixes

BuildFlow's rule is fixed, filed, or recorded; these are recorded.

- **erraudit (warnings: "project enforces samber/oops", "returns bare
  error interface").** modloc follows the how-to-golang rule for errors at
  this size: package-level sentinels and `fmt.Errorf` with `%w`. `oops`
  would be a dependency for error classes nothing here needs.
- **go-auto-upgrade (suggestions: `samber/lo`).** The loops are three to
  five lines each, two sit in test helpers; a new dependency with its own
  graph is not worth them (see `STACK.md`).
- **branching-flow (4 mixin suggestions, 1 index warning).** `File`,
  `Module` and `Totals` share their count fields on purpose and stay
  separate types: a total has no path and must never pass for a row
  (`internal/loc/model.go`). The index warning is on `headerWidths`, where
  the index comes from a range over the array it indexes.
- **library-policy (1: cobra, "USE charm.land/fang/v2 with cobra").** Every
  help and error screen is fang's: cmdguard renders through fang by
  default. The direct cobra import exists for the two lines of the root
  command cmdguard does not wrap.
- **govulncheck (2: GO-2026-7052, GO-2026-7038).** `net/http` ReverseProxy
  trailer CPU and `encoding/json/v2` error-memory, both standard library,
  both fixed in Go 1.27.5. modloc starts no HTTP server and marshals (never
  decodes) JSON on those traces; every printed trace is package-graph
  reachability through `fmt.Fprintf`/`json.Marshal` in `cli.Build`. GO-2026-6859
  (the older entry) is resolved: the toolchain is 1.27.4 (verified
  2026-12-15). These two go away when nixpkgs ships 1.27.5.
- **golangci-lint-auto-configure (1: "gohumanize is recommended, not in
  golangci-lint v2.15.0").** BuildFlow runs it as its own step,
  `go-humanize-linter`; it passes.
- **nix-checker and nix-flake-check (warnings about the flake).**
  `vendorHash` is passed inline to the `go-standard` block, where that
  module expects it. `nix flake check` warns about `homeManagerModules`
  because Home Manager is not an input of this flake: `tests/modules.nix`
  evaluates the module against a stub.

## Gotchas

- **cmdguard's middleware chain does not reach a root that runs itself.**
  `WithMiddleware` applies to commands registered through cmdguard;
  `RootCommand().RunE` bypasses it. `wireRoot` applies the recovery
  middleware by hand, or a panic in the scan crashes the process.
- **cmdguard sends unknown-flag and missing-value errors out without a
  sentinel**, and cobra prints them as a plain failure (exit 1). The root's
  `SetFlagErrorFunc` tags them, so they exit 2 like every other usage error.
- **cmdguard's help lists allowed values only for fields typed as an
  `Enum`.** A `string` flag with a `values` tag is validated but its values
  are not shown, so every help text repeats them, and `describe_test.go`
  pins the `values` tags, the help texts and the domain lists together.
- **fang capitalizes the first letter of an error** ("Scc not found") and
  abbreviates the commit to seven characters. Specs that match error text
  do so case-insensitively.
- **cmdguard's `testutil.AssertDescribeContract` is not in the published
  v5.1.0 module** (it is in the repository, after the tag). The contract
  golden in `internal/cli/testdata/describe.golden.json` is compared by
  hand; `MODLOC_UPDATE_GOLDEN=1 go test ./internal/cli` rewrites it.
- **go-output's root module registers no format.** The blank imports in
  `internal/render` are load-bearing. Its Markdown separator row is one
  character narrower than its columns; valid Markdown, cosmetic.
- **`encoding/json/v2` has no `json.NewDecoder`.** Decoding from a reader is
  `json.UnmarshalDecode(jsontext.NewDecoder(r), &v)`.
- **The auto-commit daemon** commits whatever the working tree holds, and
  its pre-commit hook reformats files (golines) between a read and a write.
  Edit with the edit tool on a fresh read, never with a search-and-replace
  over a file read earlier. Throwaway files belong in `/tmp`, never in this
  repository.
- **`buildflow --fix` also runs the dependency update** ("Updating
  module"). Take `buildflow format` for formatting, `buildflow` for the
  verdict, and `-s <tool> --fix` for one tool.
- **BuildFlow's format step does not run golines or gofumpt**; the lint
  step reports both, and its repair step applies them.
- **go-standard installs the bash completion as `modloc.bash`**, not
  `modloc` (zsh and fish keep the bare name). A check for the file by the
  bare name fails after everything else in the package is right.
- **A NixOS module check must count the package, never compare the list.**
  `environment.systemPackages` also holds the host's own tools, so
  `tests/modules.nix` asserts "exactly once when enabled, absent when
  disabled".
- **`**/testdata/**` is excluded from dprint on purpose.**
  `describe.golden.json` is compared byte for byte; a formatter pass over
  it would fail the contract spec.

## Library utilization audits (docs/review/libs/)

- **The corpus lives at `docs/review/libs/`**: `cmdguard.md`,
  `go-output.md`, `index.html` (the dashboard/index), and
  `index-screenshot.png` (the render trace, replaced under the same name
  when the page changes). Audited 2026-12-15: cmdguard/v5 @ v5.1.0 =
  latest tag, score 61/100 moderate (UNDERUSED; the gap is cmdguard's own
  untagged v5.2.0 backlog: root-run API, parse-error sentinel, testutil
  harnesses — all already filed upstream in `TODO_LIST.md`); go-output @
  v0.38.7 = latest tag, 71/100 high (ADOPTED; the one big gap is
  per-column alignment in the dispatch layer, filed upstream). Re-audit
  when either pin moves or cmdguard cuts v5.2.0.
- **`scripts/citation-sweep.py` is the citation gate for those reports.**
  It verifies every `path:line` cite (file + line range) against modloc
  and both library checkouts; `--lib name=path@ref` pins the check to a
  git ref, which matters because the cmdguard worktree was restructured
  under the audit (staged `pkg/cmdguard/v5 → core` renames by another
  session on 2026-12-15) — the audited refs are cmdguard `a0ee27d`,
  go-output `7bbbba0`. Run `--self-test` in the same command chain after
  every edit to the script.
- **The go-output pin-lag nuance:** published `markdown@v0.38.7` still
  requires the root module at v0.38.5, so `testhelpers` resolves at
  v0.38.5 in modloc's graph. Test-only, never linked into the binary;
  do not "fix" it from the consumer side.
- **Fleet counts (go.mod scan, 2026-12-15):** cmdguard 70 consumers,
  go-output 106; cmdguard itself consumes go-output. The audit's rule:
  gaps route FIX-IN-LIB (file upstream), never per-project re-implementation.
- **The dashboard screenshot is untracked on purpose.** A refresh that
  re-captures `index-screenshot.png` must NOT `git add` it: BuildFlow's
  binary-check (BC001) errors on any tracked binary, so the gate went red
  until it was untracked on 2026-12-15. The file stays beside the
  dashboard; `index.html`'s provenance section names it without linking.

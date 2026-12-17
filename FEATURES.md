# Features

Honest inventory of what modloc does, by status. The source of truth is the
code; every row says where it lives and what proves it. The status legend
under the count defines every word the section headers use.

**Last refreshed:** 2026-12-15 · library-utilization execution session · basis:
`go test ./...` with coverage, `nix flake check` (all checks passed), a full
bite-proof harness run, and the built binary run in every format.

Test count: 168 specs (Ginkgo, black-box), covering 95.5 % of the
statements. `bash scripts/test-count.sh` checks the first number.

## Status legend

- **FULLY_FUNCTIONAL** — shipped and proved: its specs and Nix checks pass
  against the current tree, and the row names where it lives and what
  proves it.
- **PARTIALLY_FUNCTIONAL** — shipped with a named gap: the row says exactly
  what remains unverified and links the TODO_LIST.md row that tracks it.
- **DEMAND_GATED** — built and working, but held until someone asks for it:
  an owner decision, not a defect.

There is no BROKEN or DISABLED row: every shipped feature passed its specs
and its Nix checks when this list was refreshed; the one
PARTIALLY_FUNCTIONAL row is the bite-proof harness, with its gap named.

## FULLY_FUNCTIONAL

### Counting

- Lines of code per logical module: every file of the language joins the
  nearest `go.mod` (Go) or `Cargo.toml` (Rust) above it; files outside every
  module land on `OTHER`, or on the root module `.` when the root is a
  module; `vendor`, `target`, `node_modules` and `.git` are never modules;
  rows by code lines, then by path. `internal/loc` (42 specs, 95.9 %).
- `scc` as the counting engine, run once per repository as a process:
  `scc --by-file --format json .`. A missing, failing or silent `scc` is a
  named error; a cancelled scan stops at once. `internal/scc` (15 specs,
  95.2 %, one golden captured from the real `scc` 4.1.0).
- Byte parity with the bash `modloc` it replaces: five TSV goldens (Go,
  Rust, `OTHER`, equal-sized modules, a path that starts with a dash) that
  the built binary must reproduce. `internal/cli/testdata/parity/`.

### Command line

- A bare `modloc` scans the current directory; paths go anywhere on the
  line, `--` ends the options, and a path with spaces or a leading dash is
  a path.
- Typed flags with allowed values: `-l/--language`, `-f/--format`,
  `--color`. A wrong value, an unknown flag or a missing value exits `2`
  before anything is scanned.
- Every path is checked before anything is printed: a missing path or a file
  exits `1` and is named.
- `--help` on stdout; `--version` and the `version` command with the commit;
  `doctor` naming the `scc` that will run; `completion` for bash, zsh and
  fish; `--no-color`; the hidden machine-readable `describe` contract,
  golden-pinned.
- Notices on stderr, never on stdout: an empty scan (with the command that
  finds the other language) and unreadable directories.
- A crash inside the counter is reported as a failure, not a stack trace.
- `internal/cli` (69 specs, 92.5 %), including specs that build the binary
  and run it as a process with the real `scc`.

### Output

- `auto`: a bordered table on a terminal, TSV when piped or redirected.
- `table` and `markdown`: numbers grouped by thousands, numeric columns
  right-aligned, a `TOTAL` row.
- `tsv`, `csv`, `json`, `jsonl`: exact numbers, no summary row, no escape
  codes; JSON counts are numbers.
- `internal/render` (42 specs, 100 %), including a registration guard that
  dispatches every concrete format through the real writer so a removed
  blank import fails a spec instead of a user's run.

### Packaging

- A Nix flake on `go-nix-helpers.flakeModules.go-standard`: the package
  wraps `scc` onto the binary's `PATH` and installs shell completions.
- `nixosModules.modloc` and `homeManagerModules.modloc`, both
  `programs.modloc.enable` with `package` defaulting to this flake's build.
- Checks: the package build runs the specs with the real `scc`;
  `package-runtime` (`tests/package-runtime.sh`) runs the wrapped binary with
  an empty environment and pins the `scc` on its `PATH`, the version stamps,
  the exit codes and the three completion files (`modloc.bash`, `_modloc`,
  `modloc.fish`); `stack-drift` (`tests/stack-drift.nix`) fails when a
  first-party module of `go.mod` has no row in `STACK.md`; `secrets` runs
  `gitleaks` over the tracked tree; the module checks evaluate both modules
  enabled and disabled (`tests/modules.nix`): the package is on the list
  exactly once when enabled and absent when disabled.

## PARTIALLY_FUNCTIONAL

- The bite-proof harness `tests/negative/run.sh`: each case breaks one
  contract in a copy of the tree and requires the matching spec or check to
  fail. 14 cases; all 12 fast ones bit on 2026-12-15 (twice, green) after
  the malformed `cli/paths_checked_one_by_one` case was repaired. The gap:
  the two `SLOW=1` cases (a package built without the `scc` wrapper, and
  without its version stamps) have never been run.

## DEMAND_GATED

- More languages (Python, TypeScript): the attribution is language-agnostic;
  a language needs a marker, an extension and two spec fixtures.
- `-l all` in one pass, `--sort`, `--top N`, `--exclude-dir`, a fleet sweep:
  ideas in [ROADMAP](ROADMAP.md), none requested yet.

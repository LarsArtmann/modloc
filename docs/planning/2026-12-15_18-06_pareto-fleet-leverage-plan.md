# Pareto execution plan — modloc fleet leverage

**Written:** 2026-12-15 18:06 · **Horizon:** next work sessions · **Repo:** modloc @ master (ahead of origin by the audit commits)
**Question this plan answers:** what is the 20% that delivers 80% — the 4% that delivers 64% — the 1% that delivers 51% — and what is the remaining 20% to reach 100%?

## Context (read this before executing)

The 2026-12-15 library utilization audit (`docs/review/libs/index.html`, `cmdguard.md`,
`go-output.md`) measured how modloc uses its two foundation libraries:

- **cmdguard/v5 @ v5.1.0** (= latest tag): **61/100, UNDERUSED-moderate**. The gap is the
  library's own untagged v5.2.0 backlog (root-run API, parse-error sentinel, unpublished
  testutil harnesses), not modloc's wiring, which the audit found exemplary.
- **go-output @ v0.38.7** (= latest tag): **71/100, ADOPTED**. One big gap: per-column
  alignment missing from the dispatch layer, which forces ~70 hand-rolled lines in modloc.
- **Fleet rule (owner ruling):** cmdguard has 70 go.mod consumers, go-output 106
  (cmdguard itself consumes go-output). Gaps route **FIX-IN-LIB** — filed upstream with
  evidence — never per-project re-implementation. Every FIX-IN-LIB task below pays
  70–106 repos at once; every ADAPT-LOCAL task pays modloc alone; nothing forks.

Sources read before ranking: modloc `TODO_LIST.md` (all three sections, including the
three rows this audit added), `ROADMAP.md`, `AGENTS.md`, `STACK.md`, cmdguard
`TODO_LIST.md` (R1 = tag v5.2.0, R6 = 25-repo fleet bump), go-output `TODO_LIST.md`
(v1.0.0 cut is an owner call there; its website rows stay in that repo — not duplicated
here), the two audit reports, and `docs/status/` (one live report, 18 days old).

**Verified still open before planning** (Step-0 duty, all re-checked 2026-12-15):

| Claim                          | Evidence command                         | Result                                                                                                                                                                                     |
| ------------------------------ | ---------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| v0.1.0 not cut                 | `git tag --list`                         | 0 tags                                                                                                                                                                                     |
| LICENSE decision open          | `head -1 LICENSE`                        | "PROPRIETARY LICENSE"                                                                                                                                                                      |
| Dependabot mirror problem live | `ls .github/dependabot.yml`              | exists                                                                                                                                                                                     |
| `rm -rf` in bite-proof harness | `grep -n 'rm -rf' tests/negative/run.sh` | line 28                                                                                                                                                                                    |
| GO-2026-6859 premise moved     | `go version`                             | **go1.27.4 — nixpkgs shipped the fix**; the row flips from "wait" to "verify + clean up" (errata below)                                                                                    |
| cmdguard worktree restructure  | `git -C ~/projects/cmdguard status`      | staged `pkg/cmdguard/v5 → core` renames by a parallel session — file upstream issues against the **stamped audit refs**, not the moving worktree (cmdguard `a0ee27d`, go-output `7bbbba0`) |

**Errata vs the old backlog:** one stale premise found and re-framed in this plan
(C22): the GO-2026-6859 row assumed nixpkgs still had Go 1.27.3. The host toolchain is
1.27.4, so the task is now a verification-and-cleanup, not a wait. Everything else in
`TODO_LIST.md` checked out as described.

## The result we want

1. The audit's evidence becomes **upstream motion**: issues filed, v5.2.0 cut, fixes
   shipped → modloc's cmdguard score climbs 61 → 70 → 77 → 84 → 86 with **zero local
   forks** and 176 repos inherit every fix.
2. modloc **ships**: v0.1.0 tagged and installable, CI confirmed on Forgejo, host
   cutover to `programs.modloc.enable`.
3. The corpus goes **green**: docs-gates freshness/audit-all un-reded, buildflow
   verdict clean, harness fast cases in CI.

## Execution graph

```mermaid
flowchart TD
    subgraph one["1% — file the audit (≈4h, unlocks 51%)"]
        A1["C1–C4 file 4 cmdguard issues<br/>(root-run API, parse sentinel,<br/>values help, testutil publish)"]
        A2["C5–C7 file 3 go-output issues<br/>(alignment, JSONL rider,<br/>separator width)"]
    end
    subgraph four["4% — carry fixes to 176 consumers (unlocks 64%)"]
        B1["C8 cut cmdguard v5.2.0<br/>(cmdguard R1, owner action)"]
        B2["C9 modloc bumps to v5.2.0<br/>+ adopts testutil harness<br/>(61→70+)"]
        B3["C11 go-output alignment patch<br/>(after C5)"]
    end
    subgraph twenty["20% — modloc ships (unlocks 80%)"]
        D1["C12 Forgejo CI confirm<br/>+ un-red docs-gates"]
        D2["C13 registration-guard spec"]
        D3["C10 cut modloc v0.1.0"]
        D4["C14 SystemNix cutover"]
        D5["C15 harness repairs"]
    end
    subgraph tail["remaining 20% — the long tail to 100%"]
        E1["C16–C19 lint review, coverage,<br/>retire bash module, harness→CI"]
        E2["C20–C25 nix legs, GO-2026-6859<br/>cleanup, README, FEATURES legend,<br/>annotate old report"]
        E3["C26–C27 owner decisions:<br/>license, dependabot"]
    end
    A1 --> B1
    A2 --> B3
    B1 --> B2
    D1 --> E1b["C19 harness cases → CI"]
    D3 --> E2b["C23 README versioned install"]
    D4 --> C18["C18 retire bash module<br/>(nixos-modules)"]
    D5 --> E1
```

## Table 1 — comprehensive plan (30–100 min tasks, ALL todos, sorted by impact × ease)

| #   | Tier | Task                                                                                                                                                                   | Effort | Impact / customer value                                                                                                   | Route (repo)                                   | Depends on  |
| --- | ---- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------- | ----------- |
| C1  | 1%   | File cmdguard issue: **root-run API** (`WithRootHandler[T]` running the full middleware chain + completion at the root) — evidence pack = `cmdguard.md` gap 1          | 45 min | Highest single lever: every one-command CLI in a 70-consumer fleet deletes its hand-wiring; unblocks spinner adoption too | cmdguard (verify-before-filing + github-voice) | —           |
| C2  | 1%   | File cmdguard issue: **sentinel/class for flag-parse failures** so `ExitCodePolicy{ByClass:{"flag":2}}` can express usage contracts — gap 2                            | 30 min | Deletes the per-consumer `SetFlagErrorFunc` workaround modloc ships today                                                 | cmdguard                                       | —           |
| C3  | 1%   | File cmdguard issue: **show `values:` in help for plain string flags** (one function in `registerStringFlagFromTag`) — gap 4                                           | 30 min | One lib function vs 70 per-repo `v5.Enum` migrations; kills modloc's triple value bookkeeping                             | cmdguard                                       | —           |
| C4  | 1%   | File cmdguard issue: **publish the testutil harnesses in v5.2.0 + add an error-returning variant** for Ginkgo fleets — gap 3                                           | 30 min | Unlocks the describe/exit harness adoption for every Ginkgo-based consumer                                                | cmdguard (link R1)                             | —           |
| C5  | 1%   | File go-output issue: **`RenderOptions.Alignments`** honored by table + markdown marshalers — `go-output.md` gap 1                                                     | 45 min | Deletes ~70 hand-rolled lines per consumer; right-aligned numbers for 106 repos                                           | go-output                                      | —           |
| C6  | 1%   | File go-output issue: **JSONL unknown renderer** (parity with JSON/YAML/TOML) — gap 3 rider                                                                            | 30 min | Small; completes the serialization registry                                                                               | go-output                                      | —           |
| C7  | 1%   | File go-output issue: **markdown separator one char narrower** (row already in `TODO_LIST.md`)                                                                         | 30 min | Cosmetic but fleet-wide; evidence already verified                                                                        | go-output                                      | —           |
| C8  | 4%   | **Cut cmdguard v5.2.0** (its R1: CHANGELOG final pass, dead-sentinel removals confirmed safe, tag + proxy propagation)                                                 | 90 min | The act that converts C1–C4 into installable versions; modloc 61→70 by bumping alone                                      | cmdguard (owner action)                        | C1–C4 filed |
| C9  | 4%   | **modloc fleet-bump to cmdguard v5.2.0 + adopt the harnesses** (delete the hand-rolled golden compare, adopt exit matrix where it fits Ginkgo)                         | 60 min | modloc's cmdguard score 61→70 with zero design changes; deletes ~15 local harness lines                                   | modloc                                         | C8          |
| C10 | 20%  | **Cut modloc v0.1.0** (annotated tag, CHANGELOG link references, prove `go install …@latest`)                                                                          | 60 min | The binary becomes installable; unblocks README sample + SystemNix pinning                                                | modloc (owner decision row)                    | —           |
| C11 | 4%   | **Implement go-output alignment** (promote the enum to root, honor it in the wrapper's `StyleFunc(row,col)` and the markdown registry, tests) — the patch for C5       | 90 min | The audit's biggest deletion: 70 lines × 106 consumers                                                                    | go-output                                      | C5          |
| C12 | 20%  | **Confirm First CI run on Forgejo + harvest the 2026-11-27 unharvested item** → docs-gates freshness/audit-all green → buildflow verdict green                         | 45 min | Un-reds the project's quality gate; closes the corpus's oldest debt                                                       | modloc (needs Forgejo access)                  | —           |
| C13 | 20%  | **Registration-guard spec**: assert `output.RegisteredTableMarshalFormats()` covers table/tsv/csv so an import tidy cannot silently break the byte-parity TSV contract | 30 min | Converts a runtime-only failure mode (TSV contract!) into a spec failure                                                  | modloc (ADAPT-LOCAL)                           | —           |
| C14 | 20%  | **SystemNix cutover** to `inputs.modloc.nixosModules.modloc` (runbook in nixos-modules `modules/modloc/README.md`)                                                     | 90 min | The host runs the Go binary; retires the bash predecessor                                                                 | SystemNix (owner deploy)                       | C10         |
| C15 | 20%  | **Bite-proof harness repairs**: fix the stale ANCHOR case, run the two `SLOW=1` cases, replace `rm -rf` with `trash`                                                   | 60 min | The contract-enforcement harness becomes fully trustworthy                                                                | modloc                                         | —           |
| C16 | tail | **`.golangci.yml` setting-by-setting review** (inherited from google-domain-detector)                                                                                  | 60 min | Lint config fits this repo on purpose, not by accident                                                                    | modloc                                         | —           |
| C17 | tail | **Coverage: close the `internal/cli` gap (Run construction-error branch) + wire the coverage floor into the BuildFlow verdict**                                        | 60 min | The 80% floor enforced locally, not just in CI                                                                            | modloc                                         | —           |
| C18 | tail | **Retire the bash modloc module** in nixos-modules (runbook steps 2–3)                                                                                                 | 45 min | Ends the dual-module era; consumers stop evaluating dead code                                                             | nixos-modules                                  | C14         |
| C19 | tail | **Harness fast cases into `.forgejo/workflows/ci.yml`**                                                                                                                | 45 min | The bite-proof runs on every push, not just locally                                                                       | modloc                                         | C12, C15    |
| C20 | tail | **Unreadable-subtree leg inside `nix build`** (confirm or fix the VACUOUS skip)                                                                                        | 30 min | Sandbox truth for the skipped-directory notice                                                                            | modloc                                         | —           |
| C21 | tail | **Evaluate `homeManagerModules.modloc` against real Home Manager** (add the input or a flake-check harness)                                                            | 45 min | The HM module stops being stub-verified                                                                                   | modloc                                         | —           |
| C22 | tail | **GO-2026-6859 cleanup** (errata: premise moved): run `buildflow -s govulncheck` on Go 1.27.4, drop the AGENTS.md non-fix note when clean                              | 30 min | One finding off the books; AGENTS.md stops lying about the Go version                                                     | modloc                                         | —           |
| C23 | tail | **README versioned-install sample** (`nix run github:LarsArtmann/modloc/v0.1.0`)                                                                                       | 30 min | The README stops tracking `master`                                                                                        | modloc                                         | C10         |
| C24 | tail | **FEATURES.md status legend** so docs-gates' vocabulary gate can judge it                                                                                              | 30 min | The corpus gate stops skipping the feature inventory                                                                      | modloc                                         | —           |
| C25 | tail | **Annotate the resolved rows in the 2026-11-26 status report** (f rows 1, 2, 3, 25, modloc half of 31) via docs-health ANNOTATE                                        | 45 min | The archive stops counting phantom work                                                                                   | modloc                                         | —           |
| C26 | tail | **License decision** (MIT vs keep proprietary) — owner call, then swap `LICENSE` or record the keep                                                                    | 30 min | A public repo with a proprietary license is a landing penalty for every external contributor                              | modloc (owner)                                 | —           |
| C27 | tail | **Dependabot on the mirror**: delete `.github/dependabot.yml` (PRs land on a push mirror and get overwritten) or record acceptance                                     | 15 min | Stops the production of unlandable PRs                                                                                    | modloc (owner call, deletion trivial)          | —           |

## Table 2 — micro breakdown (each ≤ 12 min, ALL todos, sorted by importance/impact/effort)

Run order = table order. `P` = parent comprehensive task. Tasks marked **owner** need
the owner (decision, credentials, or deploy); tasks marked **upstream** edit another
repo; everything else is modloc-local.

| M   | Task                                                                                                                                                             | Min | P   | Tier | Notes                         |
| --- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- | --- | --- | ---- | ----------------------------- |
| M01 | Load `verify-before-filing` + `github-voice` skills; re-read the audit's gap-1 evidence                                                                          | 10  | C1  | 1%   | one-time prep for all filings |
| M02 | Re-verify root-run facts at cmdguard `a0ee27d` (`cli_accessors.go:27`, `cli.go:489-492,519`) via `git show`                                                      | 8   | C1  | 1%   | cite the ref in the issue     |
| M03 | Draft + file the root-run API issue (API sketch: `WithRootHandler[T]`, chain at root, `CommandMetadata` passed)                                                  | 12  | C1  | 1%   | upstream                      |
| M04 | Annotate modloc `TODO_LIST.md` root-run row with the issue link                                                                                                  | 5   | C1  | 1%   |                               |
| M05 | Re-verify parse-error facts (`cli.go:337-343` sentinel-free wrap; unknown-flag path) at the ref                                                                  | 8   | C2  | 1%   |                               |
| M06 | Draft + file the sentinel/class issue (`ErrFlagParseFailed` on pflag errors + `flag` fact row)                                                                   | 12  | C2  | 1%   | upstream                      |
| M07 | Annotate the sentinel TODO row with the issue link                                                                                                               | 4   | C2  | 1%   |                               |
| M08 | Re-verify `enumHelp` + string codec at the tag (`type_codec_custom.go:19-25`, `type_codec_kinds.go:42-52`)                                                       | 8   | C3  | 1%   |                               |
| M09 | Draft + file the values-in-help issue (one-function fix: `registerStringFlagFromTag` honoring `tag.Values`)                                                      | 12  | C3  | 1%   | upstream                      |
| M10 | Annotate the values-help TODO row                                                                                                                                | 4   | C3  | 1%   |                               |
| M11 | Re-verify `pkg/testutil/describe_golden.go` + `exitcode.go` exist only at HEAD, not at v5.1.0                                                                    | 8   | C4  | 1%   |                               |
| M12 | Draft + file the publish-harness issue + the error-returning `CompareDescribeContract(...) error` variant ask                                                    | 12  | C4  | 1%   | upstream; link R1             |
| M13 | Annotate the testutil TODO row                                                                                                                                   | 4   | C4  | 1%   |                               |
| M14 | Re-verify alignment facts at go-output `7bbbba0` (`table/table.go:160`, `render_tabledata.go:10-19`, `tabledata.go:18-25`)                                       | 8   | C5  | 1%   |                               |
| M15 | Draft + file the `RenderOptions.Alignments` issue (with the audit's illustrative API shape)                                                                      | 12  | C5  | 1%   | upstream                      |
| M16 | Annotate the alignment TODO row                                                                                                                                  | 4   | C5  | 1%   |                               |
| M17 | Verify `serialization/jsonl.go:19-25` still lacks a JSONL unknown renderer                                                                                       | 6   | C6  | 1%   |                               |
| M18 | Draft + file the JSONL-rider issue                                                                                                                               | 10  | C6  | 1%   | upstream                      |
| M19 | Verify separator arithmetic at `markdown/markdown.go:218` vs `:235` at the ref                                                                                   | 6   | C7  | 1%   |                               |
| M20 | Draft + file the separator-width issue                                                                                                                           | 10  | C7  | 1%   | upstream                      |
| M21 | Annotate the separator TODO row                                                                                                                                  | 4   | C7  | 1%   |                               |
| M22 | Read cmdguard R1's remaining items; list what still blocks the tag                                                                                               | 10  | C8  | 4%   | upstream **owner**            |
| M23 | Confirm the five dead-sentinel removals: run cmdguard's `dead_sentinels` check, grep the fleet for removed names                                                 | 12  | C8  | 4%   | upstream                      |
| M24 | Final CHANGELOG [5.2.0] pass; cut tag v5.2.0; verify proxy + pkg.go.dev propagation                                                                              | 12  | C8  | 4%   | upstream **owner**            |
| M25 | `go get github.com/larsartmann/cmdguard/v5@v5.2.0` in modloc; build + specs                                                                                      | 10  | C9  | 4%   | after M24                     |
| M26 | Replace the hand golden compare with `testutil.AssertDescribeContract` (or the error-returning variant) in one test file; delete `MODLOC_UPDATE_GOLDEN` plumbing | 12  | C9  | 4%   |                               |
| M27 | Adopt the exit matrix where a Ginkgo-friendly path exists; otherwise record the fit gap in AGENTS.md                                                             | 10  | C9  | 4%   |                               |
| M28 | Update AGENTS.md gotchas that v5.2.0 retires; re-run the audit score delta (61→70 expected)                                                                      | 10  | C9  | 4%   |                               |
| M29 | Review modloc CHANGELOG for v0.1.0 content; write the release notes section                                                                                      | 10  | C10 | 20%  | **owner**                     |
| M30 | Cut annotated tag `v0.1.0`; push; verify module proxy serves it                                                                                                  | 10  | C10 | 20%  | **owner**                     |
| M31 | Add link references to CHANGELOG.md; prove `go install github.com/larsartmann/modloc/cmd/modloc@v0.1.0`                                                          | 10  | C10 | 20%  |                               |
| M32 | Open Forgejo runs for master; read the spec-count step result                                                                                                    | 12  | C12 | 20%  | needs **Forgejo access**      |
| M33 | Harvest/annotate the 2026-11-27 report's unharvested item (docs-health)                                                                                          | 10  | C12 | 20%  |                               |
| M34 | `docs-gates freshness .` + `--audit-all` green; `buildflow --dry-run` verdict green                                                                              | 10  | C12 | 20%  |                               |
| M35 | Write the registration-guard spec in `internal/render` (`RegisteredTableMarshalFormats` ⊇ table/tsv/csv)                                                         | 12  | C13 | 20%  |                               |
| M36 | Run specs + buildflow; confirm the new spec fails when a blank import is removed (bite it once)                                                                  | 10  | C13 | 20%  |                               |
| M37 | Read nixos-modules cutover runbook; add the `modloc` flake input + `follows` lines to SystemNix                                                                  | 12  | C14 | 20%  | **owner** deploy              |
| M38 | Switch `systems/evo-x2.nix` to `inputs.modloc.nixosModules.modloc`; `nix flake check`                                                                            | 12  | C14 | 20%  |                               |
| M39 | Deploy; prove `modloc --version` reports the Go binary on the host                                                                                               | 10  | C14 | 20%  | **owner**                     |
| M40 | Reproduce the stale ANCHOR case (`cli/paths_checked_one_by_one`, `KEEP=1`); diagnose                                                                             | 12  | C15 | 20%  |                               |
| M41 | Fix the case or its anchor; re-run harness green                                                                                                                 | 12  | C15 | 20%  |                               |
| M42 | Run the two `SLOW=1` cases; record results                                                                                                                       | 12  | C15 | 20%  |                               |
| M43 | Replace `rm -rf "$WORK"` with `trash` in `tests/negative/run.sh:28`; full run green                                                                              | 8   | C15 | 20%  |                               |
| M44 | Diff `.golangci.yml` against the fleet default set; list each non-default with its reason                                                                        | 12  | C16 | tail |                               |
| M45 | Drop unjustified excludes; `buildflow -s golangci-lint` green                                                                                                    | 12  | C16 | tail |                               |
| M46 | Cover `Run`'s construction-error branch in `internal/cli` specs                                                                                                  | 12  | C17 | tail |                               |
| M47 | Wire `scripts/coverage-floor.sh` into BuildFlow or record why not in AGENTS.md                                                                                   | 12  | C17 | tail |                               |
| M48 | nixos-modules: run retirement steps 2–3 (bash module) after the cutover is proven                                                                                | 12  | C18 | tail | upstream **owner**            |
| M49 | Add the harness's fast cases to `ci.yml`; time them locally first                                                                                                | 12  | C19 | tail | after M34/M43                 |
| M50 | Push; confirm the Forgejo run passes with the harness step                                                                                                       | 10  | C19 | tail | needs Forgejo                 |
| M51 | Run the unreadable-subtree leg inside `nix build`; record VACUOUS-or-fixed                                                                                       | 12  | C20 | tail |                               |
| M52 | Add real-Home-Manager evaluation for `homeManagerModules.modloc` (input or check harness)                                                                        | 12  | C21 | tail |                               |
| M53 | `buildflow -s govulncheck` on Go 1.27.4; confirm GO-2026-6859 gone                                                                                               | 10  | C22 | tail |                               |
| M54 | Drop the GO-2026-6859 note from AGENTS.md + TODO_LIST row when clean                                                                                             | 6   | C22 | tail |                               |
| M55 | Add the versioned install sample to README.md                                                                                                                    | 8   | C23 | tail | after M31                     |
| M56 | Write the FEATURES.md status legend section; docs-gates vocabulary gate on                                                                                       | 12  | C24 | tail |                               |
| M57 | Annotate the 2026-11-26 report rows f1, f2, f3, f25, f31-modloc (docs-health ANNOTATE)                                                                           | 12  | C25 | tail |                               |
| M58 | Owner call: license (MIT vs proprietary); record the decision                                                                                                    | 10  | C26 | tail | **owner**                     |
| M59 | Apply the license decision (swap file or record keep in AGENTS.md)                                                                                               | 8   | C26 | tail |                               |
| M60 | Owner call + delete `.github/dependabot.yml` (or record acceptance)                                                                                              | 10  | C27 | tail | **owner**                     |
| M61 | Re-run `python3 scripts/citation-sweep.py --self-test` + the three review docs after ANY audit-affecting edit                                                    | 8   | —   | gate | standing rule                 |
| M62 | After any upstream fix lands: refresh `docs/review/libs/` (re-audit trigger in AGENTS.md)                                                                        | 12  | —   | gate | standing rule                 |

## Routes and constraints (do-not-verschlimmbessern rules)

1. **Nothing forks the libraries.** Every capability gap files upstream; local
   workarounds stay exactly as documented in AGENTS.md until the lib fix ships.
2. **Upstream issues cite the stamped audit refs** (cmdguard `a0ee27d`, go-output
   `7bbbba0`), never a moving worktree — cmdguard's `pkg/→core` restructure is in
   flight in that repo.
3. **The TSV byte-parity contract and exit codes (0/1/2) are untouchable** while
   working in `internal/render` or `internal/cli` (AGENTS.md invariants).
4. **Owner-gated:** M24/M30 (tags), M37–M39 (host deploy), M48 (upstream retire),
   M58–M60 (decisions), M32/M50 (Forgejo access). Everything else is executable
   without waiting.
5. **The go-output website backlog and cmdguard's website rows stay in their own
   repos' TODO_LISTs** — this plan intentionally does not duplicate them.

## Verification loop

After each comprehensive task: `git status` → `go build ./...` → affected specs →
`buildflow --dry-run` (scope check) → full `buildflow` when the tree is code-changed.
After any `docs/review/libs/` edit: the citation sweep + `--self-test`. The plan is a
snapshot; `TODO_LIST.md` remains the living source — new tasks discovered mid-execution
get TODO_LIST rows (docs-health HARVEST pulls from this file in bulk).

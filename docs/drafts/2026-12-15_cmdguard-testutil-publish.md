<!--
Draft GitHub issue for LarsArtmann/cmdguard (SOLICITED feature request — no provenance banner).
Suggested title:
Publish the `pkg/testutil` describe/exit harnesses in v5.2.0 + error-returning variants — v5.1.0 ships the package without them, and `*testing.T` helpers don't fit Ginkgo fleets

Verification refs pinned: v5.1.0 = 671c128b (2026-11-11), master = a0ee27d (2026-12-10). Both checked read-only via `git show <ref>:<path>`.
-->

**TL;DR:** The `pkg/testutil` harnesses consumers are pointed at for contract testing — `AssertDescribeContract`, `RegisterUpdateGoldensFlag`, `AssertExitMatrix` — are not in the published v5.1.0 module (they exist only at master `a0ee27d`), so every consumer on the pin hand-rolls describe-golden comparison instead. Ask: ship them in the pending v5.2.0, and add error-returning variants so Ginkgo fleets can adopt them.

## Problem

modloc (`github.com/larsartmann/modloc`, Go CLI, pins `github.com/larsartmann/cmdguard/v5 v5.1.0` at `go.mod:7`) pins its hidden `describe` command's contract with a golden file. The harness for exactly this exists on master but not at the tag:

```go
// git -C cmdguard show v5.1.0:pkg/testutil/describe_golden.go
fatal: path 'pkg/testutil/describe_golden.go' exists on disk, but not in 'v5.1.0'
```

Both refs, pinned:

| `pkg/testutil/`                  | v5.1.0 = `671c128b` (2026-11-11) | master = `a0ee27d` (2026-12-10)                                                            |
| -------------------------------- | -------------------------------- | ------------------------------------------------------------------------------------------ |
| `describe_golden.go` (112 lines) | missing                          | `AssertDescribeContract`, `RegisterUpdateGoldensFlag`, `DescribeContractFromBinary`        |
| `exitcode.go` (308 lines)        | missing                          | `AssertExitMatrix`, `AssertExitMatrixGolden`, `RunBinary`, `AssertFailureModesExitNonZero` |
| `dead_sentinels.go` (375 lines)  | missing                          | `FindDeadSentinels`                                                                        |
| `panic_test_helpers.go`          | present                          | present (unchanged)                                                                        |

`describe_golden.go` landed post-tag in `39be10c` ("feat: add the describe-contract snapshot harness for consumer CLIs").

So the consumer on the pin re-implements it. modloc's version (`internal/cli/describe_test.go:31-45`) is a 15-line duplicate of `AssertDescribeContract`'s update/compare logic behind a `MODLOC_UPDATE_GOLDEN=1` env var instead of the harness's `-update-golden` flag convention — same write, same read, same compare, different flag name. `AGENTS.md:146-149` documents this verbatim: "cmdguard's `testutil.AssertDescribeContract` is not in the published v5.1.0 module (it is in the repository, after the tag)". The exit contract is likewise spread across five spec files instead of one `AssertExitMatrix` call.

## Goal

1. **Include the harnesses in the pending v5.2.0.** The `[5.2.0]` CHANGELOG section (2026-12-09) already lists the "`pkg/testutil` exit and contract harness" as Added, and `pkg/testutil` is part of the root module — there is no `pkg/testutil/go.mod` at `a0ee27d` — so cutting the root tag is the entire change. Nothing needs to move or get its own submodule tag.
2. **Error-returning variants alongside the `*testing.T` ones.** Current signatures:

```go
// pkg/testutil/describe_golden.go:55 @ a0ee27d
func AssertDescribeContract(t *testing.T, cli DescribeDescriber, goldenPath string)

// pkg/testutil/exitcode.go:61 @ a0ee27d
func AssertExitMatrix(t *testing.T, runner ExitRunner, mapper ExitMapper, cases []ExitCase)
```

The fleet's test policy is Ginkgo v2 + Gomega — testify is banned (modloc `STACK.md`) — and specs assert through `Expect(err)`, not `t.Fatal`. An error-returning sibling per harness, e.g. `CompareDescribeContract(cli DescribeDescriber, goldenPath string) error`, lets a Ginkgo spec pin the contract directly:

```go
Expect(testutil.CompareDescribeContract(cli, goldenPath)).To(Succeed())
```

The package already proves the shape: `FindDeadSentinels` returns `(SentinelScan, error)` (`dead_sentinels.go:64` @ `a0ee27d`) instead of taking `*testing.T`. The `Assert*` wrappers can stay one-liners over error-returning cores.

## Why the alternatives don't work

- **Vendoring `describe_golden.go` from the repo at `a0ee27d`** — copying from an untagged SHA is not a pin. It breaks "tagged versions only" dependency rules, drifts silently from the harness the next release ships, and recreates the per-repo duplication the harness exists to delete.
- **One plain stdlib test file per CLI** (the usual workaround for Ginkgo repos) — covers the describe golden, but the exit harness (`AssertExitMatrix`, `RunBinary`) is where fleet exit contracts live, and splitting a repo into two test styles to reach unpublished helpers is the bug, not the fix.
- **Wrapping the `Assert*` helpers for Ginkgo via a `testing.T`** — Ginkgo specs have no `testing.T`; only the bootstrap file does, and funneling failures through it loses the spec context Gomega reports.

Minimal change: cut v5.2.0 from current master (already pending), and in `pkg/testutil` factor the two harnesses' `t.Fatalf` bodies into error-returning functions with the `Assert*` names as thin wrappers. Existing consumers are unaffected; Ginkgo fleets get the same harness the stdlib-style consumers get.

💘 Generated with Crush

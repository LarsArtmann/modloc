<!-- Proposed title: Root-run CLIs bypass the middleware chain — add WithRootHandler -->

**TL;DR**: `WithMiddleware` and `WithCompletion` never reach a root command that runs itself — the middleware chain is only built inside `prepareCommand` for registered subcommands, so every "the root is the tool" CLI silently loses recovery, timing, timeout, and completion, and has to hand-wire cobra instead. The ask: a root-run API (`WithRootHandler[T]` or equivalent) that applies the full middleware chain and completion at the root.

Versions: cmdguard v5.1.0 (latest tag, modloc's pin). All `pkg/cmdguard/v5/` citations re-verified at `a0ee27d9de7e355b2c7cb3a963b6bbe4d2e77665` (master at audit time, 2026-12-15) — line numbers are pinned to that ref. Consumer evidence: modloc @ `96b36a1`.

## Problem

cmdguard supports subcommands end to end, but a root command that runs itself (`modloc ~/repos/foo` instead of `modloc scan ~/repos/foo`) is wired past the library:

- `RootCommand()` is a plain accessor (`pkg/cmdguard/v5/cli_accessors.go:26-29`) — nothing attaches a handler through it.
- The CLI-level middleware from `WithMiddleware` (`pkg/cmdguard/v5/cli_options.go:353`) is extracted in exactly one non-test place, inside `prepareCommand` (`pkg/cmdguard/v5/cli.go:490`, func at `:476`; definition at `:519`). The chain is built only inside a registered command's RunE (`pkg/cmdguard/v5/cli_command.go:270`). The root passes through neither.
- `WithCompletion` is a `CommandOption` (`pkg/cmdguard/v5/command_options.go:183-187`), applied as `ValidArgsFunction` only for prepared commands (`pkg/cmdguard/v5/cli_command.go:121`). Nothing in the package sets `ValidArgsFunction` on the root.

|                    | registered subcommand | root that runs itself |
| ------------------ | --------------------- | --------------------- |
| middleware chain   | yes                   | never                 |
| shell completion   | yes                   | never                 |
| cleanup hooks      | yes                   | yes                   |

One nuance worth naming, because it is the precedent: cleanup hooks DO reach a self-running root — `applyCleanupHooks` wraps existing `RunE` across the whole tree including `wrap(cli.rootCmd)` (`pkg/cmdguard/v5/cli.go:576-621`, called from `Execute` at `:699`; proven by `TestWithCleanup_FiresForRootRunE`, `pkg/cmdguard/v5/cli_cleanup_test.go:215-240`). So the execute-time root-wrap seam already exists and works — the middleware chain and completion just don't use it.

## What consumers do instead (modloc)

modloc hand-wires the whole root in `wireRoot` (`internal/cli/cli.go:158-184`):

- a direct `github.com/spf13/cobra` import (`internal/cli/cli.go:15`) — its only one — for `Use`/`Example`/`Args`/`SetFlagErrorFunc`/`RunE`
- recovery applied twice: via `WithMiddleware` for the registered `doctor` command (`internal/cli/cli.go:191`), and re-applied by hand around the root scan (`internal/cli/cli.go:178-182`), re-building `CommandMetadata{Name, FullPath}` manually
- zero completion at the root, and any other middleware (e.g. a spinner for long scans) would need the same second hand-application

## Why existing options don't cover it

- `WithMiddleware`: stored on the CLI spec, but extracted only in `prepareCommand` for registered commands (`cli.go:490`) — the root is never prepared, so the chain never wraps `rootCmd.RunE`. It cannot wrap a handler the library never builds.
- `WithCompletion`: command-scoped (`command_options.go:184`); there is no CLI-level option that sets `ValidArgsFunction` on the root.
- Manual wiring: works (modloc ships it), but it is exactly the per-consumer duplication the library exists to remove — every one-command CLI re-implements the same ~25 lines and re-imports cobra for it.

## Proposal

```go
// cli_options.go
func WithRootHandler[T any](fn func(ctx context.Context, cfg *T, args []string) error) CLIOption
```

At execute time — the same seam `applyCleanupHooks` already uses: when set, `rootCmd.RunE` resolves `ConfigFromContext[T]` and runs the full middleware chain (`buildChain` with `cli.spec.middleware`, the same call registered commands get at `cli_command.go:270`), passing `CommandMetadata{Name: cli.spec.name, FullPath: cli.spec.name, Phase: PhaseRun}` (`pkg/cmdguard/v5/middleware.go:65-70`).

Root completion falls out of the same seam: a `WithRootCompletion(CompletionFunc)` (or equivalent) sets `rootCmd.ValidArgsFunction`, which nothing sets today.

One design constraint from the cleanup precedent: both wraps hit `rootCmd.RunE`, so the root handler and `applyCleanupHooks` need a defined order — hooks must still fire around the chained handler.

## Who benefits

One-command CLIs are the most common shape in the fleet (fleet grep 2026-12-15: 70 cmdguard/v5 consumers across ~/projects). modloc deletes its entire `wireRoot` workaround (`internal/cli/cli.go:158-184`) and its only direct cobra import on day one; every "the root is the tool" repo inherits the same deletion.

💘 Generated with Crush

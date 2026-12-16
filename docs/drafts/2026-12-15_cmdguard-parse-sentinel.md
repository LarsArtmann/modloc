<!-- Draft: GitHub issue for LarsArtmann/cmdguard. SOLICITED filing (modloc audit 2026-12-15, execution plan). Verify-before-filing: all cites re-read at ref a0ee27d9de7e355b2c7cb3a963b6bbe4d2e77665 via `git show a0ee27d:<path>`. Gate 5 duplicate search 2026-12-16: no canonical issue ("exit code", "sentinel", "FlagErrorFunc", PR "exitcode" — only #11 ExitCoder-zero-code and #12 required-flag validation, different asks). File with `gh issue create --body-file <extracted body>` — title below, body = everything under the "Title" separator. -->

Proposed title: `Flag parse: unknown-flag/missing-value errors bypass ErrFlagParseFailed — ExitCodePolicy's {"flag": 2} cannot reach them`

---

Consumers cannot distinguish flag-parse failures from runtime failures: an unknown flag or a missing flag value exits 1 like any plain error — even under the `{"flag": 2}` policy `docs/EXIT_CODES.md` itself recommends — because neither error carries a cmdguard sentinel and cobra's parse step never touches the fact table. The ask: attach the existing `ErrFlagParseFailed` to the runtime parse paths (plus a root `FlagErrorFunc` for the cobra-level errors), so `ExitCodePolicy{ByClass: {"flag": 2}}` covers every usage error declaratively.

## Problem

All the pieces exist and are exported at master:

- `ErrFlagParseFailed = errors.New("failed to parse flags")` — `pkg/cmdguard/v5/errors_flags.go:7-8` @ a0ee27d
- fact row class `flag`, code `flag_parse_failed` — `pkg/cmdguard/v5/errors_facts.go:383-389` @ a0ee27d
- `ExitCodePolicy.ByClass` + rung 5 of the precedence ladder — `pkg/cmdguard/v5/errors_exit_policy.go:27,44,70` @ a0ee27d

But the two runtime parse-failure paths never attach the sentinel:

```go
// pkg/cmdguard/v5/cli.go:337-343 (setupPersistentPreRun) @ a0ee27d
cli.rootCmd.PersistentPreRunE = func(c *cobra.Command, _ []string) error {
	err := registry.ParseFlags(c, cli.config)
	if err != nil {
		return fmt.Errorf("parsing global flags: %w", err) // no sentinel
	}

// pkg/cmdguard/v5/flags_parse.go:13-18 (FlagRegistry.ParseFlags) @ a0ee27d
	err := r.parseFlag(cmd, cfg, tag)
	if err != nil {
		return fmt.Errorf("parsing flags for command %q: %w", cmd.Use, err) // no sentinel
	}
```

Unknown-flag and missing-value errors fail even earlier, inside cobra's own parse step, before `PersistentPreRunE` runs — and cmdguard sets no `FlagErrorFunc` anywhere in the ref tree (zero non-test hits for `FlagErrorFunc`/`SetFlagErrorFunc`), so those surface completely unclassified. `ErrFlagParseFailed` today only wraps construction-time flag registration (`pkg/cmdguard/v5/cli.go:295-308` @ a0ee27d), which fires once, not per invocation.

Result per failure mode:

| failure                        | sentinel in chain         | class     | exit under `{"flag": 2}` |
| ------------------------------ | ------------------------- | --------- | ------------------------ |
| missing required flag          | `ErrRequiredFlag`         | `flag`    | 2                        |
| invalid enum value             | `ErrInvalidEnum`          | `flag`    | 2                        |
| unknown flag                   | none                      | `unknown` | 1                        |
| `--flag` without value         | none                      | `unknown` | 1                        |
| value conversion in ParseFlags | none (sentinel-free wrap) | `unknown` | 1                        |

The most common usage errors are exactly the ones the documented mapping cannot reach — rung 6, "anything else -> 1" (`docs/EXIT_CODES.md:20-21` @ a0ee27d). They also get no `Hint:` line, since hints fire only on classified errors (`pkg/cmdguard/v5/errors_facts.go:440-451` @ a0ee27d).

## Minimal change

1. Wrap the `PersistentPreRunE` parse error with the sentinel that already exists: `fmt.Errorf("%w: parsing global flags: %w", ErrFlagParseFailed, err)` (`pkg/cmdguard/v5/cli.go:340` @ a0ee27d).
2. Set `cli.rootCmd.SetFlagErrorFunc` once in the same setup, wrapping with `ErrFlagParseFailed`. Cobra walks the parent chain for the hook, so one line on the root covers every command's unknown-flag and missing-value errors.

No new fact row needed — `flag_parse_failed`/`flag` is already in the table (`errors_facts.go:383-389`). This extends the sentinel's existing identity from registration time to invocation time.

## Consumer evidence — modloc

modloc pins `github.com/larsartmann/cmdguard/v5 v5.1.0` (`go.mod:7` @ modloc 96b36a1) and documents usage-error-exits-2 as its exit contract. It works around this today:

- `internal/cli/cli.go:166-168` — `root.SetFlagErrorFunc` tagging pflag errors with a local `errFlagUsage`; its direct cobra import exists only for this hook
- `internal/cli/cli.go:216-231` — `isUsageError` hand-checking `errFlagUsage`, `v5.ErrFlagParseFailed`, `v5.ErrInvalidEnum`, then `v5.NewExitError(2, ...)` at `:233-241`

With the sentinel attached at the lib, that whole mechanism collapses into one option: `v5.WithExitCodePolicy(v5.ExitCodePolicy{ByClass: map[string]int{"flag": 2}})`.

## Why the alternatives don't work

- Per-consumer `SetFlagErrorFunc`: works, but it is boilerplate every CLI repeats (modloc did), and it still cannot feed `ExitCodePolicy` — the consumer re-implements classification the lib already owns.
- String-matching message text: couples consumers to pflag's exact wording ("unknown flag: --x" vs "unknown shorthand flag: 'x' in -x"), which drifts across versions — and it contradicts cmdguard's own contract: "scripts and agents switch on them via the JSON error envelope's error_code field instead of parsing messages" (`pkg/cmdguard/v5/errors_facts.go:409-414` @ a0ee27d).
- Leaving it as-is: `EXIT_CODES.md`'s worked example (`{"flag": 2}` makes a required-flag error exit 2, line 20) silently does not hold for the two failure modes users hit most.

Same seam, already half-built: `NewFlagErrorWithSuggestion` and the "(did you mean --x?)" rendering exist (`pkg/cmdguard/v5/errors.go:80-115` @ a0ee27d) with no production call site — the flag-error hook is the natural place to connect that too.

Versions: cmdguard master @ a0ee27d (323 commits past tag v5.1.0 = 671c128, 2026-11-11; sentinel, fact table, and policy are unreleased — CHANGELOG [5.2.0], 2026-12-09), audited from consumer repo modloc @ 96b36a1 on 2026-12-15.

💘 Generated with Crush

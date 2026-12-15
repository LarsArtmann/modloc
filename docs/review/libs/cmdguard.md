# cmdguard utilization audit — modloc

> Reviewed: cmdguard/v5 @ v5.1.0 (checkout HEAD a0ee27d9de7e355b2c7cb3a963b6bbe4d2e77665), modloc pin v5.1.0, modloc @ cb9faaa, 2026-12-15. Auditor: mindy-cmdguard-audit (glm-5.3-flash); orchestrator QC pass 2026-12-15 (34 unqualified cross-repo citations prefixed, checkout-state note corrected).

## Verdict

**UNDERUSED-moderate (61 of 100; 13.5 leveraged of 22 applicable).**

modloc is an exemplary consumer of the surface cmdguard published at v5.1.0: typed flag structs with `values` validation, the Builder, the exit-code contract, the describe contract, the fang screens, and the auto `version` command are all adopted and pinned by tests. The shortfall to "superb" concentrates in six capabilities, and four of them are gaps in the library that modloc has already diagnosed and queued as upstream rows in its own TODO_LIST.md (root-run support, parse-error sentinels, values-tag help, unpublished testutil). In other words: the distance to full utilization is mostly the fleet's next release, not modloc's negligence. Where the published surface DOES offer something modloc forgoes (Enum-typed flag fields, `WithDoctorCheck`), the forgoing is documented and defensible but one item (Enum) is cheap to adopt today. modloc cannot be a superb cmdguard consumer past ~61% until the lib closes its own gaps; the correct next action is to land those in cmdguard (70 fleet consumers inherit them), not to work around them further.

## Version currency

- modloc pins `github.com/larsartmann/cmdguard/v5 v5.1.0` (go.mod:7). The tag's commit is `671c128b6157b25c44a320e59417668162bbfbb3` (2026-11-11, "style: wrap long literals in the table-spacing test for golines"). `git tag --list | sort -V` confirms v5.1.0 is the latest root tag; v5.2.0 is **not tagged** (its heading exists in cmdguard's CHANGELOG.md, dated 2026-12-09, and TODO_LIST row R1 still tracks cutting the tag).
- cmdguard checkout HEAD a0ee27d is on `master`, synced with origin/master (no ahead/behind commits). At audit time `git status --porcelain` showed modified `.github/workflows/release.yml`, seven `go.sum` files, and `website/package.json` (the repo's own auto-commit train mid-flight); the QC pass re-checked and found the checkout clean, and none of the transiently dirty files touched `pkg/`, so the API survey is unaffected either way.
- `git log v5.1.0..HEAD --oneline` is 325 commits (mostly auto-commits; 49 non-chore commits). The consumer-relevant delta since the tag, from the CHANGELOG [5.2.0] section and verified against `git diff v5.1.0..HEAD --stat -- pkg/`:
  - `cmdguard/pkg/testutil/describe_golden.go` (+112) - `AssertDescribeContract`, `RegisterUpdateGoldensFlag`, `DescribeContractFromBinary`.
  - `cmdguard/pkg/testutil/exitcode.go` (+308) - `AssertExitMatrix`, `AssertExitMatrixGolden`, `RunBinary`, exit-process helpers.
  - `cmdguard/pkg/testutil/dead_sentinels.go` (+375) - `FindDeadSentinels`.
  - core: `ExecuteToExit`/`ExecuteWithArgsToExit`, `ExitCodePolicy` + `WithExitCodePolicy` (`cmdguard/pkg/cmdguard/v5/errors_exit_policy.go`), `pristine_help.go` (+59), error-code/hint fact-table additions, five dead-sentinel removals (TODO_LIST R1: "additions only; no fleet consumer names the removed sentinels").
- What modloc misses by staying on the tag: the two testutil harnesses that replace code modloc hand-rolls today (golden update flag, exit-code assertions), and the opt-in exit policy. Staying put is still the right call: v5.2.0 is not tagged, the fleet bump script has not run (TODO_LIST R6 pins 25 consumers to v5.1.0), and a `replace` against an untagged SHA would break modloc's "public dependencies only, tagged versions" wiring rule (STACK.md). See RECONSIDER-WHEN.

## Usage map

The import is `v5 "github.com/larsartmann/cmdguard/v5/pkg/cmdguard/v5"` in three files: `internal/cli/cli.go:14`, `internal/cli/describe_test.go:11`, `internal/cli/helpers_test.go:16`. Every touchpoint, verified by reading the file at the cited line:

Construction and execution

- `v5.NewCLI(Name, short, Config{}, opts...)` - `internal/cli/cli.go:109-114` (with `v5.WithCLILong(long)` appended to the option slice).
- `*v5.CLI[Config]` as the wiring handle - `internal/cli/cli.go:108`, `:159`.
- Options: `v5.WithCLIVersion` (`internal/cli/cli.go:190`), `v5.WithCLICommit` when the stamp is non-empty (`internal/cli/cli.go:194-196`), `v5.WithMiddleware(v5.RecoveryMiddleware[Config]())` (`internal/cli/cli.go:191`).
- `v5.NewCommand("doctor", v5.NoFlags{}, handler, v5.WithShort(...))` - `internal/cli/cli.go:121-126`.
- `v5.NewBuilder` + `v5.Try` + `b.Build()` - `internal/cli/cli.go:128-131`.
- `cli.ExecuteWithArgs(ctx, args)` - `internal/cli/cli.go:204`, re-tagged via `isUsageError` (`internal/cli/cli.go:216-231`) and `usageError` -> `v5.NewExitError(2, err)` (`internal/cli/cli.go:233-241`).
- `v5.ExitCode` in `Main` (`internal/cli/cli.go:81`) and in the test harness (`internal/cli/helpers_test.go:225`).

Root command (past cmdguard's registration)

- `cli.RootCommand()` - `internal/cli/cli.go:160`; the test harness also calls `RootCommand().SetOut/SetErr` (`internal/cli/helpers_test.go:222-223`).
- Hand-set cobra fields: `root.Use = Name + " [flags] [repo...]"` (`internal/cli/cli.go:161`), `root.Example` (`:162`), `root.Args = cobra.ArbitraryArgs` (`:165`), `root.SetFlagErrorFunc` wrapping `errFlagUsage` (`:166-168`).
- `root.RunE` resolves `v5.ConfigFromContext[Config]` (`internal/cli/cli.go:173`) and applies `v5.RecoveryMiddleware[Config]()` by hand around the scan, passing `v5.CommandMetadata{Name: Name, FullPath: Name}` (`internal/cli/cli.go:178-182`).

Flag struct and tags

- `Config` fields with `default:`, `flag:`, `help:`, `short:`, `values:` tags - `internal/cli/cli.go:41-43`. No `env:`, `required:`, `local:`, `hidden:`, `count:`, `validate:`, `prompt:`, `secret:` tags.

Tests

- `c.Describe()` -> `*v5.CLIDescription` (`internal/cli/describe_test.go:24-28`), `c.WriteDescription(&buf)` (`:36`), golden compared by hand behind `MODLOC_UPDATE_GOLDEN=1` (`:38-44`).
- Contract cross-checks: every allowed value appears in its flag's help (`internal/cli/describe_test.go:64-70`); defaults pinned for `--language/--format/--color/--help/--no-color` (`:72-86`).

Wiring shape: `cmd/modloc/main.go` -> `cli.Main` -> `v5.ExitCode(Run(...))`; `Build(env)` constructs the CLI and registers `doctor`; `wireRoot` turns the root into the scan. The direct `github.com/spf13/cobra` import (`internal/cli/cli.go:15`) exists only for the root's `Args` validator and flag-error hook (STACK.md:31).

What modloc deliberately does NOT wire: cmdguard's battery `doctor` is shadowed - modloc registers its own `doctor` first, and the battery skips registration when `hasCommand("doctor")` (`cmdguard/pkg/cmdguard/v5/cli_batteries.go:63`). The auto `version` command is accepted (`internal/cli/usage_test.go:80-97` passes through `WithCLIVersion`).

## Capability inventory

| Capability | Status | Consumer evidence | Library evidence |
| --- | --- | --- | --- |
| **Construction and execution** | | | |
| Typed CLI construction (`NewCLI` + `CLIOption`) | Fully Leveraged | internal/cli/cli.go:109-114 | cmdguard/pkg/cmdguard/v5/cli.go:166; cmdguard/FEATURES.md:31 |
| Builder error collection (`NewBuilder`/`Try`/`Build`) | Fully Leveraged | internal/cli/cli.go:128-131 | cmdguard/FEATURES.md:35; cmdguard/pkg/cmdguard/v5/cli_builder.go |
| Subcommand registration (`NewCommand`, `NoFlags`, `WithShort`) | Fully Leveraged | internal/cli/cli.go:121-126 | cmdguard/FEATURES.md:114,124 |
| Root command as the worker (root-run support) | Missed Opportunity | internal/cli/cli.go:159-184 hand-sets Use/Example/Args/RunE; cobra import internal/cli/cli.go:15; STACK.md:31 "the two lines cmdguard does not wrap" | No root-handler API exists: `RootCommand()` is a plain accessor (cmdguard/pkg/cmdguard/v5/cli_accessors.go:27); middleware is extracted only inside `prepareCommand` for registered commands (cmdguard/pkg/cmdguard/v5/cli.go:489-492,519) |
| `ExecuteWithArgs` + `ExitCode` mapping | Fully Leveraged | internal/cli/cli.go:81,204 | cmdguard/pkg/cmdguard/v5/cli_errors_json.go:73 |
| `NewExitError` custom exit codes | Fully Leveraged | internal/cli/cli.go:233-241 | cmdguard/pkg/cmdguard/v5/errors.go:234 |
| Usage-error classification (sentinels for parse errors) | Partially Used | internal/cli/cli.go:216-231 checks `ErrFlagParseFailed`+`ErrInvalidEnum`; SetFlagErrorFunc tags pflag errors by hand (`:166-168`); AGENTS.md:133-135 | `PersistentPreRunE` wraps parse failures without a sentinel: `fmt.Errorf("parsing global flags: %w", err)` (cmdguard/pkg/cmdguard/v5/cli.go:337-343); unknown-flag errors never pass through it |
| **Flag system** | | | |
| Struct-tag flags (`flag`/`short`/`default`/`help`/`values`) | Fully Leveraged | internal/cli/cli.go:41-43; defaults validated at construction | cmdguard/README.md:474-498; cmdguard/FEATURES.md:152-167 |
| Enum-typed flag fields (`v5.Enum`) | Missed Opportunity | plain `string` + `values:` tags (internal/cli/cli.go:41-43), so help texts repeat the values (`:36-38` comment) and `parseOptions` re-parses (internal/cli/scan.go:71-88) | `Enum` type + `enumHelp` appends "(one of: ...)" to help (cmdguard/pkg/cmdguard/v5/types_enum.go:17; cmdguard/pkg/cmdguard/v5/type_codec_custom.go:19-25, present at v5.1.0 - verified via `git show v5.1.0:...`) |
| `env:` tags + `WithEnvPrefix` | Not Applicable | No env-driven flags exist; DOMAIN_LANGUAGE.md defines the interface as flags+positionals only | cmdguard/README.md:325-339 |
| Config files + precedence chain | Not Applicable | modloc is a pure function of argv+cwd; no config surface is in the domain language | cmdguard/README.md:629-643; cmdguard/FEATURES.md:269-292 |
| Typed value types (`FilePath`, `Port`, ...) for path validation | Not Applicable | Repos are positionals, not flags (internal/cli/cli.go:165), so flag-type validators cannot reach them; hand check at internal/cli/scan.go:102-117 | cmdguard/pkg/cmdguard/v5/types_filepath.go; validators bind flags (cmdguard/pkg/cmdguard/v5/flags.go:205) |
| Flag typo suggestions | Partially Used | Flag typos benefit (exit-2 table covers `--bogus`, internal/cli/usage_test.go:71); unknown words are treated as repo paths, so command suggestions are inert | cmdguard/pkg/cmdguard/v5/flags_suggest.go; cmdguard/FEATURES.md:158-159 |
| **Help, screens, battery commands** | | | |
| fang help/error screens | Fully Leveraged | AGENTS.md:110-113 "Every help and error screen is fang's"; USAGE asserted internal/cli/usage_test.go:21 | Default `useFang: true` (cmdguard/pkg/cmdguard/v5/cli.go:175) |
| Auto `version` command (`WithCLIVersion`/`WithCLICommit`) | Fully Leveraged | internal/cli/cli.go:190-196; specs internal/cli/usage_test.go:80-97 | cmdguard/FEATURES.md:73-74; cmdguard/pkg/cmdguard/v5/version.go:20 |
| Auto `doctor` + `WithDoctorCheck` | Partially Used | modloc shadows the battery doctor with bespoke `runDoctor` (internal/cli/doctor.go:10-19, registered internal/cli/cli.go:121-126); pin asserted internal/cli/doctor_test.go:15-32 | Battery skips when a `doctor` exists (cmdguard/pkg/cmdguard/v5/cli_batteries.go:63); `WithDoctorCheck` (cmdguard/pkg/cmdguard/v5/doctor.go:69) and `DoctorCommand` (cmdguard/pkg/cmdguard/v5/doctor.go:96) unused |
| Hidden `describe` command | Fully Leveraged | ships free; contract pinned programmatically internal/cli/describe_test.go:24-44 | cmdguard/FEATURES.md:51; cmdguard/pkg/cmdguard/v5/describe.go:194-240 |
| Help groups / aliases / deprecation | Not Applicable | Two commands, no grouping need (internal/cli/cli.go:107-135) | cmdguard/FEATURES.md:127-130 |
| Positional-args validators (`WithExactArgs`/`WithArgsPassthrough`) | Not Applicable | 0..N repos is `cobra.ArbitraryArgs` set by hand (internal/cli/cli.go:163-165); the lib options are command-level only | cmdguard/README.md:552-553; cmdguard/FEATURES.md:140-141 |
| **Errors and exit codes** | | | |
| Error hints (`Hint:` line) | Fully Leveraged | Inherited automatically for enum/flag errors; AGENTS.md:140-142 pins fang error styling | cmdguard/pkg/cmdguard/v5/errors_facts.go:47-51; cmdguard/FEATURES.md:364 |
| JSON error envelope (`--output` + `error_code`) | Not Applicable | Would couple error output to a format flag the TSV contract forbids (AGENTS.md:68-73: "A new feature may add formats; it never changes TSV or the exit codes") | cmdguard/pkg/cmdguard/v5/cli_errors_json.go:14-127 |
| `ExitCodePolicy` class-to-code mapping | Missed Opportunity | Cannot be adopted at pin (unreleased) and cannot express modloc's contract until parse errors carry a class (see gap 2) | cmdguard/pkg/cmdguard/v5/errors_exit_policy.go:17-72; unreleased (CHANGELOG [5.2.0]) |
| **Middleware and lifecycle** | | | |
| `RecoveryMiddleware` | Partially Used | Applied twice: via `WithMiddleware` for `doctor` (internal/cli/cli.go:191) and by hand for the root (`:178-182`), because the chain never wraps `RootCommand().RunE` (AGENTS.md:129-132) | `cliToCobraCommand` receives `extractMiddleware()` only in `prepareCommand` (cmdguard/pkg/cmdguard/v5/cli.go:490,519); `RecoveryMiddleware` at cmdguard/pkg/cmdguard/v5/middleware.go:162 |
| `Timing`/`Timeout`/`ContextMiddleware` | Not Applicable | No timing output contract; unbounded scan duration is a feature (repositories of ~100k files, STACK.md scale row) | cmdguard/pkg/cmdguard/v5/middleware.go:115-158 |
| Pre/Post-run and `WithCleanup` hooks | Not Applicable | The scan is stateless; nothing to clean (internal/cli/scan.go:35-66) | cmdguard/FEATURES.md:100 |
| DI scope (`Provide`/`Invoke`/`Scope`) | Not Applicable | modloc's explicit `Environment` struct injection (internal/cli/cli.go:53-67) replaces it at lower cost; no services or lifecycle | cmdguard/FEATURES.md:197-208 |
| Signals + graceful shutdown (v5 defaults) | Fully Leveraged | Default-on; cancellation reaches the counter via `loc.Scan(ctx, ...)` (internal/cli/scan.go:51) | cmdguard/pkg/cmdguard/v5/cli.go:179-182 (spec defaults), FEATURES.md:85-86 |
| **Tests and sub-modules** | | | |
| `testutil.AssertDescribeContract` | Missed Opportunity | Hand-rolled golden update behind `MODLOC_UPDATE_GOLDEN=1` (internal/cli/describe_test.go:38-44); AGENTS.md:143-146 | Exists only at HEAD: `git diff v5.1.0..HEAD --stat -- pkg/` adds cmdguard/pkg/testutil/describe_golden.go; the fleet's cmdguard skill documents it without a version caveat; modloc TODO_LIST.md:97-99 |
| `testutil.AssertExitMatrix` / exit harness | Missed Opportunity | Exit contract spread over five spec files (internal/cli/usage_test.go:59-78, internal/cli/scan_test.go:75-200, doctor_test.go, binary_test.go) | cmdguard/pkg/testutil/exitcode.go exists only at HEAD; harness requires `*testing.T` while modloc specs are Ginkgo |
| `spinner` sub-module | Missed Opportunity | No liveness during long scans; the contract would be safe (stderr, non-TTY auto-skip) | cmdguard/spinner (cmdguard/FEATURES.md:236); adoption would need the same manual root application as recovery (gap 1) |
| `lint` sub-module (CG001-CG008) | Partially Used | modloc is BuildFlow-gated (STACK.md:41-42) and BuildFlow consumes the cmdguard-lint provider (cmdguard/FEATURES.md:408), but modloc itself imports nothing from lint and the repo gives no evidence its gate runs the rules | cmdguard/lint; published lint/v0.4.0 |
| `glamour` sub-module | Not Applicable | Help is prose; Long/Example contain no markdown (internal/cli/cli.go:143-156) | cmdguard/glamour (cmdguard/FEATURES.md:385) |
| `prompts` sub-module | Not Applicable | A pipe-first batch tool; prompting would break the stdout contract (AGENTS.md:82-84) | cmdguard/prompts (cmdguard/FEATURES.md:386) |
| `telemetry` sub-module | Not Applicable | No tracing surface, no service context | cmdguard/telemetry (cmdguard/FEATURES.md:388) |
| `flightrecorder` sub-module | Not Applicable | One-shot batch CLI; nothing long-lived to record traces for | cmdguard/flightrecorder (cmdguard/FEATURES.md:389) |
| `schema` sub-module | Not Applicable | Config is three strings; the describe contract is already machine-readable (internal/cli/testdata/describe.golden.json) | cmdguard/schema (cmdguard/FEATURES.md:391) |
| `manpage` sub-module | Not Applicable | Unusable: absent from the worktree at HEAD, and its latest tag pins cmdguard **v3** | `git ls-tree manpage/v0.1.0 manpage/` exists; `git show manpage/v0.1.0:manpage/manpage.go` imports `cmdguard/v3` |

## Score derivation

- Rows N = 37. N/A rows = 15 (env tags, config files, FilePath-on-positionals, help groups, positional validators, JSON envelope, Timing/Timeout middleware, cleanup hooks, DI, glamour, prompts, telemetry, flightrecorder, schema, manpage). Applicable A = 37 - 15 = **22**.
- Fully = 11 (rows: NewCLI, Builder, subcommand registration, Execute+ExitCode, NewExitError, struct tags, fang screens, auto version, hidden describe, error hints, signals).
- Partial = 5 -> 2.5 (usage-error classification, typo suggestions, doctor, recovery, lint).
- Missed = 6 -> 0 (root-run, Enum fields, ExitCodePolicy, describe harness, exit harness, spinner). Misused = 0.
- score = round(100 x (11 + 2.5) / 22) = round(100 x 13.5 / 22) = round(61.4) = **61**.
- **13.5 leveraged of 22 applicable - moderate band (50-69).**

## Gaps and opportunities

Ranked by impact x ease.

1. **Root-run support in the library** (FIX-IN-LIB - highest impact).
   - Lib offers: nothing. `RootCommand()` is a raw accessor (cmdguard/pkg/cmdguard/v5/cli_accessors.go:27); `extractMiddleware` is consulted only when a command is registered through `prepareCommand` (cmdguard/pkg/cmdguard/v5/cli.go:489-492,519); `WithExample`/`WithShort`/args validators are command options (cmdguard/README.md:533-556).
   - modloc does instead: hand-sets `root.Use`, `root.Example`, `root.Args`, `root.SetFlagErrorFunc`, and `root.RunE` (internal/cli/cli.go:159-184), imports cobra for it (internal/cli/cli.go:15), and applies recovery twice (`:178-182` vs `:191`). STACK.md:31 documents the cobra dependency as "only for the two lines cmdguard does not wrap", and STACK.md:27's revisit trigger ("cmdguard offers a root-run API without cobra types") remains unmet - no such API exists at v5.1.0, verified against the source.
   - Impact: removes modloc's only direct cobra import, the double recovery wiring, and the hand-rolled Use/Example/Args lines; one-command CLIs are the most common shape in a 70-consumer fleet, so every "the root is the tool" repo inherits the fix. Also unblocks flag-value/positional completion at the root (cmdguard's `WithCompletion` is likewise command-only).
   - Snippet (lib side):
     ```go
     // cli_options.go
     func WithRootHandler[T any](fn func(ctx context.Context, cfg *T, args []string) error) CLIOption
     // prepare time: the root RunE resolves ConfigFromContext, runs the full
     // middleware chain (buildChain with cli.spec.middleware), and passes
     // CommandMetadata{Name: cli.spec.name, FullPath: cli.spec.name}.
     ```
     modloc then deletes internal/cli/cli.go:159-183 down to `WithRootHandler(scanFromRoot)` + `WithRootExample(examples)` + `WithRootArgs(...)` and drops the cobra import.
   - modloc TODO row exists: TODO_LIST.md:90-91 ("A root command that runs itself bypasses the middleware chain"). File against cmdguard, do not fork the idea locally.

2. **Sentinel + class for flag-parse failures** (FIX-IN-LIB).
   - Lib offers: `ErrFlagParseFailed` and `ErrInvalidEnum` sentinels, a canonical fact table that feeds `classifyError`, `ErrorCode`, hints, and `ExitCodePolicy.ByClass` (cmdguard/pkg/cmdguard/v5/errors_facts.go:18-51; cmdguard/pkg/cmdguard/v5/errors_exit_policy.go:64-72) - but pflag's unknown-flag and missing-value errors bypass the sentinel: they surface from cobra's own parse step or from `PersistentPreRunE`'s sentinel-free wrap `fmt.Errorf("parsing global flags: %w", err)` (cmdguard/pkg/cmdguard/v5/cli.go:337-343).
   - modloc does instead: `SetFlagErrorFunc` wraps such errors with a local `errFlagUsage` sentinel (internal/cli/cli.go:166-168), and `isUsageError` maps three sources to exit 2 (internal/cli/cli.go:216-231). AGENTS.md:133-135 and TODO_LIST.md:94-96 document the workaround.
   - Impact: every fleet consumer wanting "usage error = 2, failure = 1" deletes a local tagging mechanism; with a class attached, modloc's whole contract becomes one option:
     ```go
     v5.WithExitCodePolicy(v5.ExitCodePolicy{ByClass: map[string]int{"flag": 2}})
     ```
   - Snippet (lib side): inside `setupPersistentPreRun` and the root's flag-error path, wrap as `fmt.Errorf("%w: parsing global flags: %w", ErrFlagParseFailed, err)` and register a `flag-parse` fact row (errors_facts.go) so `classifyError` returns the `flag` class for pflag errors too.

3. **Publish v5.2.0 (and lint/v0.5.0), then bump the fleet** (FIX-IN-LIB, process).
   - Lib offers: `testutil.AssertDescribeContract`, `RegisterUpdateGoldensFlag`, `DescribeContractFromBinary` (cmdguard/pkg/testutil/describe_golden.go:24-112) and the exit harness (cmdguard/pkg/testutil/exitcode.go:61-118) - all present at HEAD, none reachable from the v5.1.0 pin (verified via `git diff v5.1.0..HEAD --stat -- pkg/`).
   - modloc does instead: golden capture/compare by hand behind `MODLOC_UPDATE_GOLDEN=1` (internal/cli/describe_test.go:38-44; AGENTS.md:143-146), exit assertions spread across five spec files.
   - Impact: deletes ~15 lines of harness code and centralizes the exit contract; TODO_LIST R1/R6 in cmdguard already track the tag and the 25-repo bump. One friction to raise while filing: the harness is `*testing.T`-bound, and the fleet's test policy is Ginkgo (modloc STACK.md:41) - either document the "one plain stdlib test file per CLI" pattern or add an error-returning variant (`CompareDescribeContract(w, goldenPath) error`) so Ginkgo specs can call it.
   - Classification stays FIX-IN-LIB (cut the tag); the adoption afterwards is a one-line ADAPT-LOCAL per CLI.

4. **Show `values:` in help for plain string flags, or adopt `v5.Enum`** (FIX-IN-LIB preferred, ADAPT-LOCAL alternative).
   - Lib offers: `enumHelp` decorates help with "(one of: ...)" only when the field type is `Enum` (cmdguard/pkg/cmdguard/v5/type_codec_custom.go:19-25, verified present at v5.1.0); the plain string codec registers `tag.Help` verbatim (cmdguard/pkg/cmdguard/v5/type_codec_kinds.go:42-52). The enum error's own hint points at "--help text" (cmdguard/pkg/cmdguard/v5/errors_facts.go:47-51), so the hint lies for string flags.
   - modloc does instead: every help text repeats its allowed values (internal/cli/cli.go:41-43), `describe_test.go` pins values tags + help texts + domain lists together (`:47-70`), and AGENTS.md:136-139 records why.
   - Impact: the lib fix is one function (`registerStringFlagFromTag` honoring `tag.Values`) and benefits every string+values consumer fleet-wide; it collapses modloc's triple bookkeeping. The local alternative works today at the pin:
     ```go
     Language v5.Enum `default:"go" flag:"language" help:"Language to count: its files, and the modules its marker declares (go.mod, Cargo.toml)" short:"l" values:"go,rust"`
     // handler: loc.Parse(cfg.Language.String())
     ```
     (`describe.golden.json` and the defaults spec shift with it - the Type column of `FlagDescription` changes.)
   - modloc TODO row exists: TODO_LIST.md:92-93. File the lib change; adopt Enum only if the lib fix stalls past the next pin bump.

5. **Replace bespoke `doctor` with the battery doctor + `WithDoctorCheck`** (NOT-WORTH).
   - Lib offers: battery doctor with DI health checks, `WithDoctorCheck[T](name, run)` custom checks, config diagnostics (cmdguard/pkg/cmdguard/v5/doctor.go:69,96; cmdguard/FEATURES.md:103-104,328).
   - modloc does instead: its own `doctor` command with a pinned one-line output format `scc  ok  <path> (<version>)` (internal/cli/doctor.go:16; doctor_test.go:15-19); the battery skips because the name is taken (cmdguard/pkg/cmdguard/v5/cli_batteries.go:63).
   - Why not: modloc registers no DI services and no config file, so the battery doctor's health-check and config sections would render empty scaffolding around the one scc probe; switching would churn a pinned output contract for zero user-visible gain. Revisit only if the fleet converges on battery-doctor output as the standard doctor shape.

6. **Spinner middleware for long scans** (NOT-WORTH).
   - Lib offers: `spinner.Middleware[T]` on stderr with non-TTY auto-skip (cmdguard/FEATURES.md:236).
   - modloc does instead: silence; notices only (internal/cli/scan.go:119-142).
   - Why not: blocked on gap 1 (middleware never reaches the root, so it needs the same manual application modloc already pays for recovery), and the marginal liveness gain does not justify a second hand-applied middleware before the root gap closes. Revisit when gap 1 lands.

## Submodule map

| Module train | Latest local tag @ HEAD | Used by modloc? | Verdict | One-line reason |
| --- | --- | --- | --- | --- |
| root `v5` | v5.1.0 (671c128b) | Yes | ADOPTED core | The whole CLI is wired on it (internal/cli/cli.go:14) |
| `flightrecorder` | flightrecorder/v0.2.0 | No | Not Applicable | One-shot batch CLI; no long-lived process whose traces would be captured |
| `glamour` | glamour/v0.3.0 | No | Not Applicable | Help is prose; no markdown in Long/Example (internal/cli/cli.go:143-156) |
| `lint` | lint/v0.4.0 | Indirect | Partially Used | BuildFlow consumes the cmdguard-lint provider (cmdguard/FEATURES.md:408) but modloc's own gate running CG001-CG008 is not verifiable from this repo |
| `manpage` | manpage/v0.1.0 | No | Not Applicable | Module deleted from the worktree (no manpage/ at HEAD); its tag pins cmdguard v3, so it cannot serve a v5 consumer |
| `prompts` | prompts/v0.3.0 | No | Not Applicable | Pipe-first tool; interactive prompting would violate the stdout contract (AGENTS.md:82-84) |
| `schema` | schema/v0.1.0 | No | Not Applicable | Three-string config; the describe contract already serves machines |
| `spinner` | spinner/v0.3.0 | No | Missed Opportunity (small, deferred) | Safe liveness signal for long scans, but blocked on the root-middleware gap and marginal today |
| `telemetry` | telemetry/v0.3.0 | No | Not Applicable | No tracing surface or service context in a single-binary counter |

## Fleet argument

Fleet grep 2026-12-15, go.mod scan over ~/projects: cmdguard/v5 has **70** fleet consumers, go-output **106**; cmdguard itself consumes go-output. The owner's rule - no per-project re-implementation of shared capability - cuts these findings cleanly:

- Belong in the lib (every one of the 70 benefits):
  - Gap 1 (root-run support): the one-command CLI is the fleet's most common shape; today every such consumer hand-wires Use/Args/RunE and re-applies recovery. This is exactly the "shared capability" the rule names, and modloc's STACK.md revisit trigger ("cmdguard offers a root-run API without cobra types") is the fleet-wide signal.
  - Gap 2 (parse-error sentinel/class): exit-code contracts are per-consumer policy but the classification is lib-owned; without the sentinel, 70 repos each invent a `SetFlagErrorFunc` wrapper (modloc did).
  - Gap 3 (publish v5.2.0 + fleet-bump): the tag-and-bump machinery (`scripts/fleet-bump.sh`) exists precisely for this; 25 consumers are waiting on it (TODO_LIST R6).
  - Gap 4 (values-tag help): one function in `registerStringFlagFromTag`; the alternative (each consumer switching to `v5.Enum`) is 70 per-project migrations - the rule says fix the lib.
  - Also fleet-worthy while filing: a Ginkgo-friendly (error-returning) variant of the testutil harness, since the fleet's testing policy is Ginkgo, not testify.
- modloc-local (ADAPT-LOCAL at most): adopting `v5.Enum` fields if the lib fix stalls; the doctor output shape (domain contract, pinned in modloc's own specs); the golden file itself.
- NOT-WORTH anywhere: spinner and doctor-battery adoption are marginal for the whole fleet of small CLIs; do not spend lib effort there until a consumer asks.

## RECONSIDER-WHEN

The verdict flips from UNDERUSED-moderate toward ADOPTED when all of these hold:

1. **v5.2.0 is tagged and the fleet bump reaches modloc** (`go.mod` pin > v5.1.0). That alone converts two Missed rows (describe harness, exit harness) to Fully and lifts the score to 15.5/22 = 70 (high band) with zero modloc design changes - `MODLOC_UPDATE_GOLDEN` and the hand golden comparison are replaced by `testutil.AssertDescribeContract` in one plain test file.
2. **A root-run API ships** (`WithRootHandler` or equivalent, with the middleware chain and completion applied at the root). That converts the root-run row to Fully, recovery to Fully (single application point), and removes the direct cobra import: +1.5 -> 17/22 = 77.
3. **Flag-parse errors carry a sentinel/class** so `ExitCodePolicy{ByClass: {"flag": 2}}` expresses modloc's contract: usage-error classification goes Fully, ExitCodePolicy goes Fully: +1.5 -> 18.5/22 = 84.
4. **values-tag help ships (or modloc adopts `v5.Enum`)**: +0.5 -> 19/22 = 86 - very high band.

If instead the lib stalls and modloc locally adopts `v5.Enum` plus a stdlib-test adapter for the (by then published) harnesses, modloc reaches the same ~86 without any lib change - but that is the per-project path the fleet rule forbids; prefer filing and waiting.

Conversely, do nothing if none of the four land: staying on v5.1.0 with the documented workarounds remains correct until then.

## Verify block

```bash
# --- versions and tags ---
cd /home/lars/projects/cmdguard
git tag --list | sort -V | tail -30                 # v5.1.0 is the latest root tag
git rev-parse HEAD                                  # a0ee27d9de7e355b2c7cb3a963b6bbe4d2e77665
git branch --show-current                           # master
git status --porcelain | head                       # NOT clean: go.sums + release.yml + website/package.json
git log -1 --format='%H %ci %s' v5.1.0              # 671c128b... 2026-11-11
git log origin/master..HEAD --oneline | head        # empty: synced with origin
git log v5.1.0..HEAD --oneline | wc -l              # 325
git diff v5.1.0..HEAD --stat -- pkg/ | tail -8      # adds cmdguard/pkg/testutil/describe_golden.go + exitcode.go
git show v5.1.0:pkg/cmdguard/v5/type_codec_custom.go | sed -n '18,32p'   # enumHelp values-in-help AT the tag
git tag --list | sort -V | grep -E '^(flightrecorder|glamour|lint|manpage|prompts|schema|spinner|telemetry)/'
git ls-tree --name-only manpage/v0.1.0 manpage/     # manpage existed at its tag...
git show manpage/v0.1.0:manpage/manpage.go | sed -n '13,18p'             # ...pinned to cmdguard v3
git ls-tree --name-only HEAD | grep -c manpage      # 0: module gone from the worktree

# --- modloc side ---
cd /home/lars/projects/modloc
git rev-parse HEAD                                  # cb9faaa1ff95fe4aa3ba5d7495e8e6226b59f641
rg -n 'cmdguard' --type go internal/ go.mod
grep -n 'v5\.' internal/cli/*.go                    # every API symbol (counts: cli.go 17, tests 2 files)
sed -n '41,43p' internal/cli/cli.go                 # the values-tagged Config fields
sed -n '159,184p' internal/cli/cli.go               # wireRoot hand-wiring
sed -n '36,44p' internal/cli/describe_test.go       # hand-rolled golden update

# --- fleet counts (orchestrator-provided, sanity-checked locally) ---
grep -l 'larsartmann/cmdguard/v5' ~/projects/*/go.mod 2>/dev/null | grep -v '/cmdguard/' | wc -l
grep -l 'larsartmann/go-output' ~/projects/*/go.mod 2>/dev/null | grep -v '/go-output' | wc -l
```

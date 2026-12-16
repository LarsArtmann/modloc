<!-- Proposed title: Show `values:` in help for plain string flags — today only `Enum` fields list them -->

**TL;DR**: A plain `string` field with a `values:"a,b,c"` tag is validated against those values, but they never appear in `--help` — the "(one of: ...)" suffix is reserved for `Enum`-typed fields, so every consumer hand-copies each allowed list into its help texts and those copies drift from the tags. The ask: honor `tag.Values` in the string flag's help — `registerStringFlagFromTag` (`pkg/cmdguard/v5/type_codec.go:29`) is the one function; alternatively export the `enumHelp` formatting so consumers can reuse it.

Versions: cmdguard v5.1.0 (latest tag, modloc's pin). All `pkg/cmdguard/v5/` citations re-verified at `a0ee27d9de7e355b2c7cb3a963b6bbe4d2e77665` (master at audit time, 2026-12-15) — the four cited files are byte-identical between `v5.1.0` and that ref, so line numbers hold at both. Consumer evidence: modloc @ `98c947e`.

## Problem

A `string` field with a `values:` tag gets full validation — the list is read at parse time, default time, and config time:

- `pkg/cmdguard/v5/flags.go:226` — `validateTag` calls `validateEnumValue` for every tag regardless of field type; `flags.go:262-277` rejects a value outside `tag.Values` with `ErrInvalidEnum: ... allowed: [go rust]`
- `pkg/cmdguard/v5/flag_bounds.go:103-109` — a `default:` outside the list is rejected at construction
- `pkg/cmdguard/v5/config.go:94-102` — config-file values are checked against the same list

But registration drops the list on the floor:

```go
// pkg/cmdguard/v5/type_codec.go:29 (registerStringFlagFromTag)
func registerStringFlagFromTag(flags *pflag.FlagSet, tag FlagTag) error {
	registerStringFlag(flags, tag.Name, tag.Short, tag.Default, tag.Help) // tag.Values ignored

	return nil
}
```

`Enum` fields get the treatment (`pkg/cmdguard/v5/type_codec_custom.go:19-25`):

```go
// pkg/cmdguard/v5/type_codec_custom.go:19 (enumHelp)
enumHelp := func(tag FlagTag) string {
	if len(tag.Values) > 0 {
		return fmt.Sprintf("%s (one of: %s)", tag.Help, strings.Join(tag.Values, ", "))
	}

	return tag.Help
}
```

The plain `string` kind is wired to the plain register func (`pkg/cmdguard/v5/type_codec_kinds.go:42-52`) — that is the entire difference.

Worse: the invalid-value error itself sends users to help. The `ErrInvalidEnum` fact hint is "use one of the allowed values listed in this flag's --help text" (`pkg/cmdguard/v5/errors_facts.go:47-51`). For string flags, help never lists them — the hint is wrong for exactly the flags that can produce the error.

|                                | `v5.Enum` field                                    | plain `string` + `values:`       |
| ------------------------------ | -------------------------------------------------- | -------------------------------- |
| validated against `tag.Values` | yes                                                | yes (`flags.go:226`, `:262-277`) |
| values shown in `--help`       | yes ("(one of: ...)" `type_codec_custom.go:19-25`) | no (`type_codec.go:29-33`)       |

## What consumers do instead (modloc)

modloc pins `github.com/larsartmann/cmdguard/v5 v5.1.0` (`go.mod`). Three string flags with `values:` tags — each help repeats its own list by hand, and a source comment records why:

```go
// internal/cli/cli.go:40 — Config; comment at :36-38:
// "Each help names its allowed values: cmdguard lists them for
// Enum-typed flags only, and a reader of --help should never have to guess."
Language string `default:"go"   flag:"language" help:"Language to count (go, rust): ..." short:"l" values:"go,rust"`
Format   string `default:"auto" flag:"format"   help:"Output format (auto, table, tsv, csv, json, jsonl, markdown); ..." short:"f" values:"auto,table,tsv,csv,json,jsonl,markdown"`
Color    string `default:"auto" flag:"color"    help:"Colors of the table and Markdown output (auto, always, never)" values:"auto,always,never"`
```

The describe contract test then pins all three copies together: `Values` must equal the domain lists (`internal/cli/describe_test.go:47-59`) and every value must appear in the help text (`:64-69`). Tag, help, and domain list — three copies per flag, held in sync only by tests.

## Why existing options don't cover it

- Typing the fields as `v5.Enum`: works today — it is the escape hatch modloc documents — but it is a field-type migration per flag (handlers re-parse the value through `Enum`), strictly bigger than printing the tag the flag already carries, and every string+values consumer repeats the migration.
- `WithHelpTransform` (`pkg/cmdguard/v5/cli_options.go:15,21`): hands the consumer the rendered `*cobra.Command`, not the tags — the values still have to be hand-copied into the transform.
- `Describe()` exposes `Values` (`pkg/cmdguard/v5/describe.go:215`) — that is the machine-readable contract at runtime, not the `--help` screen a user reads.

## Proposal

One function: in `registerStringFlagFromTag`, append the values to the usage string when `len(tag.Values) > 0` — same "(one of: %s)" format as `enumHelp`. `Enum` behavior is unchanged, string flags without `values:` are unchanged, and the help a user sees becomes:

```
-l, --language string   Language to count: its files, and the modules its marker declares (go.mod, Cargo.toml) (one of: go, rust) (default "go")
```

Equivalent alternative with the same effect: export the formatting (e.g. `HelpWithValues(tag FlagTag) string`) so consumers that build flags themselves can reuse it instead of re-implementing the suffix.

## Who benefits

Every consumer combining `string` fields with `values:` tags — the audit's fleet grep found 70 cmdguard/v5 consumers across ~/projects. modloc's help texts drop their hand-copied lists and its `:64-69` contract test keeps passing via library-injected values; the three-copies-per-flag bookkeeping collapses to the tag.

💘 Generated with Crush

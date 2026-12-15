# go-output utilization audit — modloc

> Reviewed: go-output @ v0.38.7 (checkout HEAD 7bbbba0831484192dce94588b12d0efb94db1fe1), modloc pin v0.38.7 (root + delimited + markdown + table direct), modloc @ cb9faaa, 2026-12-15. Auditor: saskia-go-output-audit (glm-5.3-flash); orchestrator QC pass 2026-12-15 (score recount corrected 70 → 71, two citations re-anchored).

## Verdict

**ADOPTED** (score 71/100, high band) — modloc uses go-output the way the library asks to be used: one `*output.Table` built once (internal/render/render.go:79-104), dispatched through the registry (`output.RenderTable`, internal/render/render.go:53-57) with blank-import activation for the two trains it renders (internal/render/render.go:13,15), the root `ColorMode` enum wired end-to-end from the `--color` flag (internal/cli/scan.go:82) into both render paths, and markdown alignment done through the library's own `SetAlign` API rather than post-processing (internal/render/render.go:70-72). What is hand-rolled around the lib is mostly forced, not negligent: the registry cannot carry per-column alignment, so modloc duplicates `markdown.Write`'s body to reach `SetAlign` (internal/render/render.go:66-75) and pads terminal numbers by hand (internal/render/render.go:172-218) — both are go-output capability holes (see Gap 1), not modloc reinventing what the lib offers. The genuine local misses are small: no registration guard over the load-bearing blank imports, and a typed-JSON path that exists in the lib (`RenderUnknown`) but is deliberately not worth adopting today. "Superb" is close; the honest phrase is "superb within what v0.38.7 exposes, with the residue of three lib gaps visible in modloc's own source".

## Version currency

- Pin = latest: `git tag --list | sort -V` ends at `v0.38.7`, and every train modloc touches is tagged at v0.38.7 (`delimited/v0.38.7`, `markdown/v0.38.7`, `table/v0.38.7`, root `v0.38.7`). modloc is current.
- `git log v0.38.7..HEAD --oneline` = 32 commits, none tagged. Content: a `daghtml` rewrite (`f0994f2` feat(daghtml): rewrite DAG layout, a11y, add Node test harness), dependency refreshes across all 19 modules (`c643029`), release-engineering fixes (`27c5935`, `90fb2a6`), and ~25 `chore: auto-commit` passes. CHANGELOG's `[Unreleased]` says "Nothing yet" for Added and Fixed (go-output/CHANGELOG.md:7-15). **Nothing in the delta touches table, markdown, delimited, or root — modloc misses nothing by staying on the tag.**
- One currency nuance found: modloc resolves `go-output/testhelpers` and `testhelpers/graphtest` at **v0.38.5**, not v0.38.7 (`go list -m`), because the _published_ `markdown@v0.38.7`/`delimited@v0.38.7` go.mods still pin siblings at v0.38.5 — the checkout's HEAD go.mods say v0.38.7 (bumped post-tag by the auto-commit train). Harmless: testhelpers is a test-only dep of the lib's own modules and never links into modloc's binary. It is the known "sibling pins bumped to the last release" convention (go-output/AGENTS.md:96), visible from the consumer side.

## Usage map

Import sites (all of them, `rg -n 'go-output' --type go`):

- internal/render/render.go:12 — root `github.com/larsartmann/go-output` (named).
- internal/render/render.go:13 — `_ "github.com/larsartmann/go-output/delimited"` — **blank import, load-bearing**: delimited's `init()` registers `WriteTSV`/`WriteCSV` as table marshalers (go-output/delimited/tsv.go:11-19, go-output/delimited/csv.go:12-24). Without it, `output.RenderTable(data, FormatTSV, ...)` returns `*UnsupportedFormatError` (go-output/render_tabledata.go:60-62). modloc's AGENTS.md claim "the root module registers no format" is verified: root pre-registers only _capability metadata_ (shape → formats, go-output/shape.go:73-88); every marshaler comes from a submodule `init()`.
- internal/render/render.go:14 — `github.com/larsartmann/go-output/markdown` (named).
- internal/render/render.go:15 — `_ "github.com/larsartmann/go-output/table"` — blank import; registers `renderStyledTable` for `FormatTable` (go-output/table/table.go:20-22).
- internal/render/format.go:16, internal/cli/scan.go:12, internal/render/helpers_test.go:10, internal/render/write_test.go:11, internal/cli/describe_test.go:12 — root enum/error use in flag wiring and specs.

Every lib symbol modloc touches:

| Symbol                                                                      | Where used                                                                        | What for                                                |
| --------------------------------------------------------------------------- | --------------------------------------------------------------------------------- | ------------------------------------------------------- |
| `output.NewTable(headers)`                                                  | internal/render/render.go:80                                                      | the one `*Table` all six formats render from            |
| `(*output.Table).AddRow([]string)`                                          | internal/render/render.go:96                                                      | module rows                                             |
| `(*output.Table).SetFooter([]string)`                                       | internal/render/render.go:100                                                     | TOTAL row (human formats only)                          |
| `output.RenderTable(data, format, opts)`                                    | internal/render/render.go:53-57                                                   | table, tsv, csv dispatch                                |
| `output.RenderOptions{Writer, ColorMode}`                                   | internal/render/render.go:56                                                      | writer injection + color                                |
| `output.Format(o)` conversion                                               | internal/render/format.go:106-108                                                 | modloc `Output` → lib wire format                       |
| `output.ParseColorMode(s)`                                                  | internal/cli/scan.go:82                                                           | `--color` flag parsing                                  |
| `output.ColorMode` / `ColorModeNever` / `ColorModeAuto` / `ColorModeAlways` | internal/render/helpers_test.go:47, internal/render/write_test.go:144,155,191,233 | deterministic spec rendering + color specs              |
| `output.AllColorModes`                                                      | internal/cli/describe_test.go:102                                                 | `--color` allowed values in help/contract               |
| `markdown.NewMarkdownTableFromTable(data)`                                  | internal/render/render.go:67                                                      | markdown renderer prepopulated from the same `*Table`   |
| `(*markdown.MarkdownTable).SetColorMode`                                    | internal/render/render.go:68                                                      | color passthrough                                       |
| `(*markdown.MarkdownTable).SetAlign(col, markdown.AlignRight)`              | internal/render/render.go:70-72                                                   | right-align the five numeric columns via `---:` markers |
| `output.WriteRenderedRawFrom(w, md.Render, "markdown", "markdown")`         | internal/render/render.go:74                                                      | shared render-then-write tail with `%w` error wrapping  |
| blank `delimited`, blank `table`                                            | internal/render/render.go:13,15                                                   | format registration                                     |

Hand-rolled around the lib, and why:

- **`alignNumbers` + `headerWidths`** (internal/render/render.go:172-218): left-pads every numeric cell to its column width because the terminal table has no alignment API (see Gap 1). Runs only for `OutputTable`; the footer is padded too (split happens after padding, internal/render/render.go:89-93).
- **`writeMarkdown`** (internal/render/render.go:63-75): a body-for-body copy of `markdown.Write` (go-output/markdown/cqrs.go:23-33) plus the `SetAlign` loop. Exists solely because neither the registry path (`RenderOptions` has Title/Writer/ColorMode only, go-output/render_tabledata.go:10-19) nor the CQRS `Config` (ColorMode only, go-output/markdown/cqrs.go:13-21) can express alignment.
- **`number`** (internal/render/render.go:145-151): `humanize.Comma` vs `strconv.Itoa` — thousands grouping. go-output has no number formatting anywhere (grep: no humanize/Comma in lib production code); cells are strings by design (go-output/tabledata.go:18-25).
- **`footer`** (internal/render/render.go:154-170): computes the TOTAL row via `loc.Totals.Add` — domain logic, correctly outside the lib.
- **`writeJSON`/`writeJSONL`** (internal/render/json.go:26-45): `encoding/json/v2` encoders over a typed `row` struct (internal/render/json.go:14-22). The lib's JSON table path emits string-valued objects (`ToMapSlice` → `[]map[string]string`, go-output/serialization/cqrs.go:18-32), which would print `"files": "2"` — modloc's contract needs JSON numbers, so this is typed serialization the lib cannot express for a `*Table` (see Gap 4 for the near-miss alternative).
- **`Format`/`Output` enums, `Parse`, `Names`, `Resolve`, `isHuman`** (internal/render/format.go:19-108): deliberate domain narrowing — `--format` accepts 7 values, not the lib's 16 (`output.ParseFormat` would admit `yaml`, `d2`, ... which modloc does not render). `auto` is resolved to a concrete `Output` before writing, so "write auto" is unrepresentable (internal/render/format.go:73-98), and `Write`'s default case turns any non-concrete output into `ErrUnknownFormat` (internal/render/render.go:58-59).

The TSV contract and how safely it rides on delimited internals: the parity goldens (internal/cli/testdata/parity/*.tsv, five fixtures; byte-compared in internal/cli/binary_test.go:115-129 via `goldenText` at internal/cli/binary_test.go:253-259) pin `repo\tmodule\tfiles\tcode\tcomment\tblank\tlines`, one header, one row per module, nothing after. modloc's exposure to delimited is narrow and safe: the bytes come from `encoding/csv` with `Comma='\t'` (go-output/delimited/delimited.go:16-24) — fields containing the delimiter/quote/newline get RFC-4180-quoted, everything else is verbatim; header always written when headers exist, footer appended **only** if `Table.HasFooter()` (go-output/delimited/csv.go:116-132), and modloc sets a footer only for human formats (internal/render/render.go:85-101), so TSV/CSV can never grow a TOTAL row. `WriteTSV` streams row-by-row and flushes with error check (go-output/delimited/cqrs.go:30-34, go-output/delimited/csv.go:134-138). The residual risk is not delimited's code but its _behavior contract_: a quoting or trailing-newline change in `encoding/csv` usage would break parity — which is exactly why Gap 2's registration guard plus the existing parity suite are the right safety net.

## Capability inventory

Format registry and dispatch

| Capability                                              | Status             | Consumer evidence                                                                                                               | Library evidence                                                                                                                |
| ------------------------------------------------------- | ------------------ | ------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| Blank-import format registration (delimited + table)    | Fully Leveraged    | internal/render/render.go:13,15 with load-bearing comments                                                                      | go-output/delimited/tsv.go:11-19, go-output/table/table.go:20-22, go-output/AGENTS.md "Registry dispatch via init()"            |
| `RenderTable` unified dispatch for table/tsv/csv        | Fully Leveraged    | internal/render/render.go:52-57                                                                                                 | go-output/render_tabledata.go:45-64 (validate → marshaler lookup)                                                               |
| Unknown-format rejection with own sentinel              | Fully Leveraged    | internal/render/render.go:58-59 (`ErrUnknownFormat`); pinned by internal/render/write_test.go:214-226                           | go-output/render_tabledata.go:60-62 (`UnsupportedFormatError` unused by modloc by design: closed `Output` enum rejects earlier) |
| `output.Format` as wire token                           | Partially Used     | internal/render/format.go:105-108 (conversion only); modloc keeps its own 7-value domain enum (internal/render/format.go:22-46) | go-output/format.go:4-71 (`ParseFormat`, `AllowedValues`, `IsValid` unused — deliberate narrowing, correct)                     |
| `ParseEnum`/`EnumAllowedStrings` for flag parsing       | Missed Opportunity | internal/render/format.go:50-66 hand-rolls `Parse` + `Names` (join loop)                                                        | go-output/enum.go:10-33 (`ParseEnum`, `ContainsEnum`, `EnumAllowedStrings`), go-output/color.go:40-60 shows the canonical shape |
| `RegisteredTableMarshalFormats` as a registration guard | Missed Opportunity | internal/render/render.go:13,15 rely on blank imports with no spec asserting they took effect                                   | go-output/render_tabledata.go:107-111 (exported registry query, unused in modloc)                                               |

Terminal table

| Capability                                                                          | Status             | Consumer evidence                                                                                                        | Library evidence                                                                                                                                                                                                                                                                                                 |
| ----------------------------------------------------------------------------------- | ------------------ | ------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Lipgloss table via registry (rounded borders, bold header/footer, alternating rows) | Fully Leveraged    | internal/render/write_test.go:161-181 pins exact box-drawing output                                                      | go-output/table/table.go:24-28,156-194                                                                                                                                                                                                                                                                           |
| Column alignment                                                                    | Missed Opportunity | internal/render/render.go:172-218 hand-pads numeric cells; AGENTS.md:91-92 records the workaround                        | go-output/table/table.go:160 discards the column (`func(row, _ int)`); `RenderOptions` carries no alignment (go-output/render_tabledata.go:10-19); lipgloss itself supports per-column alignment (`Style.Align`, verified via `go doc charm.land/lipgloss/v2.Style.Align`) — the wrapper just does not expose it |
| Footer/TOTAL row                                                                    | Fully Leveraged    | internal/render/render.go:99-101,154-170; TOTAL rendered bold, pinned internal/render/write_test.go:169                  | go-output/table/table.go:106-117 (bold via footerRowIndex), go-output/README.md:323-343                                                                                                                                                                                                                          |
| Number grouping (thousands separators)                                              | Not Applicable     | internal/render/render.go:145-151 delegates to `go-humanize`                                                             | Lib has no number formatting (grep over production code: none) — cells are strings by design; modloc's shared dependency for this is `go-humanize`, not a lib gap                                                                                                                                                |
| ColorMode end-to-end (flag → parse → render)                                        | Fully Leveraged    | internal/cli/scan.go:82-85; internal/cli/describe_test.go:102; color specs internal/render/write_test.go:183-194,228-241 | go-output/color.go:40-66 (`ParseColorMode`, `ShouldColor`), go-output/render_tabledata.go:17-18                                                                                                                                                                                                                  |

Markdown

| Capability                                      | Status          | Consumer evidence                                                                                                                                              | Library evidence                                                                                                                                                                   |
| ----------------------------------------------- | --------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Markdown renderer                               | Partially Used  | internal/render/render.go:66-75 uses the legacy constructor API and bypasses both the registry and the CQRS `Write` to reach `SetAlign`                        | go-output/markdown/cqrs.go:13-33 (`Config` has ColorMode only), go-output/markdown/registry.go:11-39 (registry path honors Title/ColorMode, not alignment)                         |
| Alignment markers (`---:`) for numeric columns  | Fully Leveraged | internal/render/render.go:70-72; pinned output internal/render/write_test.go:112-118                                                                           | go-output/markdown/markdown.go:23-37 (`Alignment`, `AlignRight`), go-output/markdown/markdown.go:93-99,245-256                                                                     |
| Markdown footer (second separator + bold TOTAL) | Fully Leveraged | internal/render/write_test.go:116-117,128-129                                                                                                                  | go-output/markdown/markdown.go:109-115,264-272                                                                                                                                     |
| Escaping of cell content (pipes, newlines)      | Fully Leveraged | internal/render/render.go:66-75 passes raw repo/module paths; spec internal/render/write_test.go:52-62 proves CSV quoting; markdown escaping is inside the lib | go-output/markdown/markdown.go:153-163 applies `escape.MarkdownCell` (go-output/escape/escape.go:155), added in v0.38.0 (go-output/CHANGELOG.md:147) — modloc delegates, correctly |

Delimited

| Capability                                                | Status          | Consumer evidence                                                                               | Library evidence                                                                                              |
| --------------------------------------------------------- | --------------- | ----------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| TSV via registry (byte-parity contract)                   | Fully Leveraged | internal/render/write_test.go:19-40; parity goldens internal/cli/binary_test.go:115-129         | go-output/delimited/tsv.go:11-19, go-output/delimited/csv.go:104-141 (header/rows/footer/flush)               |
| CSV via registry (auto-quoting)                           | Fully Leveraged | internal/render/write_test.go:44-62 (comma-path quoting pinned)                                 | go-output/delimited/csv.go:12-24, go-output/delimited/delimited.go:16-34 (`encoding/csv` quoting)             |
| Streaming writers (`CSVWriter`/`TSVWriter` used directly) | Not Applicable  | modloc renders complete small reports in one call; the registry path already streams internally | go-output/delimited/cqrs.go:12-44 — direct writer use would add API surface for no row-count modloc ever hits |

JSON

| Capability                                           | Status             | Consumer evidence                                                                    | Library evidence                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| ---------------------------------------------------- | ------------------ | ------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| serialization JSON-table path                        | Not Applicable     | internal/render/json.go:14-30 — contract needs JSON numbers (`"files": 2`)           | go-output/serialization/cqrs.go:18-32 emits `[]map[string]string` via `ToMapSlice` → string values only                                                                                                                                                                                                                                                                                                                                                                                                          |
| Typed JSON/JSONL via `RenderUnknown` + `JSONLWriter` | Missed Opportunity | internal/render/json.go:26-45 hand-rolls both encoders (67 lines of stdlib plumbing) | go-output/serialization/json.go:18-27 (`RegisterUnknownRenderer(FormatJSON, renderJSONUnknown)` — typed data, `Deterministic`, 2-space indent, trailing `\n`: byte-identical to modloc's `writeJSON` for its `[]row`); go-output/serialization/jsonl.go:32-53 (`JSONLWriter.Encode` = same `MarshalEncode` semantics as modloc's loop). No JSONL unknown renderer is registered (go-output/serialization/jsonl.go:19-25) — modloc would drive the writer directly. modloc deliberately does not adopt: see Gap 4 |

Shared infrastructure

| Capability                                                      | Status          | Consumer evidence                                                                                                                                                                                                                                                                                                  | Library evidence                                                                                                                                                                   |
| --------------------------------------------------------------- | --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `WriteRenderedRawFrom` (render + write + `%w` wrap in one call) | Fully Leveraged | internal/render/render.go:74; broken-destination spec proves cause preservation for every format, internal/render/write_test.go:197-211                                                                                                                                                                            | go-output/write_rendered.go:68-84                                                                                                                                                  |
| `Table.Validate` / `AddRowChecked`                              | Partially Used  | table/tsv/csv get `Validate()` implicitly through `RenderTable` (go-output/render_tabledata.go:51-53); the markdown path skips it, and `AddRowChecked` (go-output/tabledata.go:53) is never used — modloc's compile-time `[columnCount]string` headers (internal/render/render.go:36-38) make the risk theoretical | go-output/tabledata.go:43-64,133-156                                                                                                                                               |
| CQRS `TableBuilder` fluent construction                         | Partially Used  | internal/render/render.go:80-103 uses the legacy mutable `NewTable`/`AddRow`/`SetFooter` trio; both are supported, the builder is the v0.30 idiom                                                                                                                                                                  | go-output/table_builder.go (README:81-123, go-output/AGENTS.md:138)                                                                                                                |
| `RenderOptions.Title`                                           | Not Applicable  | modloc prints no document title; its output contracts start at the header row                                                                                                                                                                                                                                      | go-output/markdown/registry.go:19-28 (title + row-count preamble exists, unused)                                                                                                   |
| Escape/sanitization train (direct use)                          | Fully Leveraged | no direct import needed — all of modloc's formats sanitize inside the lib                                                                                                                                                                                                                                          | go-output/escape/escape.go:12,17,34,40,155; markdown/markup renderers call it at render time (go-output/AGENTS.md:156) — modloc delegates, correctly                               |
| testhelpers assertions                                          | Not Applicable  | modloc tests with Ginkgo/Gomega matchers (internal/render/write_test.go)                                                                                                                                                                                                                                           | go-output/testhelpers/helpers.go is `testing.T`-based and zero-dep by design (cannot import `output`; go-output/AGENTS.md:177) — a thinner assert set than modloc's existing stack |
| Golden-file pattern (`x/exp/golden` + `-update`)                | Not Applicable  | modloc already implements the equivalent by hand: parity goldens + `MODLOC_UPDATE_GOLDEN` (internal/cli/describe_test.go:31-34, internal/cli/binary_test.go:253-259)                                                                                                                                               | go-output/AGENTS.md:127 — adopting the lib's pattern would add a dependency for a mechanism modloc already owns                                                                    |

Trains modloc does not need

| Capability                       | Status         | Consumer evidence                                                                                                                                                   | Library evidence                                   |
| -------------------------------- | -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------- |
| tree train (ASCII hierarchy)     | Not Applicable | a LOC report is flat rows; no hierarchy to draw                                                                                                                     | go-output/tree/tree.go                             |
| graph train (DOT/Mermaid)        | Not Applicable | no node-edge data in line counts                                                                                                                                    | go-output/graph/dot.go, go-output/graph/mermaid.go |
| d2 train                         | Not Applicable | same — diagram output is not a modloc contract                                                                                                                      | go-output/d2/d2.go                                 |
| plantuml train                   | Not Applicable | same                                                                                                                                                                | go-output/plantuml/plantuml.go                     |
| daghtml train                    | Not Applicable | interactive SVG DAGs for dependency graphs; modloc has none                                                                                                         | go-output/daghtml/render.go                        |
| markup train (HTML/XML/AsciiDoc) | Not Applicable | not among the seven `--format` values; adding HTML would be a domain decision, not a utilization gap (TSV contract explicitly permits new formats, AGENTS.md:70-73) | go-output/markup/markup.go                         |
| nom train (NOM progress)         | Not Applicable | a scan is one `scc` subprocess and a render — no long-running workflow to visualize; notices go to stderr (internal/cli/scan.go:121-142)                            | go-output/nom/ (go-output/FEATURES.md:233-256)     |
| tui train (Bubble Tea)           | Not Applicable | batch CLI; no interactive surface                                                                                                                                   | go-output/tui/                                     |
| bdd train                        | Not Applicable | test-only Ginkgo suite of the lib itself, no reusable surface                                                                                                       | go-output/bdd/*_test.go                            |
| serialization YAML/TOML          | Not Applicable | no `--format yaml                                                                                                                                                   | toml` in modloc's domain                           |

## Score derivation

- N (rows) = 37
- Not Applicable = 16 (one-line reasons above)
- A (applicable) = 37 - 16 = **21**
- Fully Leveraged = 13 (rows: blank-import registration; RenderTable dispatch; unknown-format rejection; lipgloss table; footer/TOTAL; ColorMode; alignment markers; markdown footer; TSV; CSV; WriteRenderedRawFrom; cell-escape delegation; escape-train delegation — the two delegation rows grade Fully Leveraged: the lib does the work, modloc routes to it correctly)
- Partially Used = 4 (`output.Format` wire token; markdown renderer; Validate/AddRowChecked; TableBuilder) → 4 × 0.5 = 2.0
- Missed Opportunity = 4 (ParseEnum helpers; registration guard; table column alignment; typed JSON/JSONL) → 0
- Misused = 0
- Score = round(100 × (13 + 2.0 + 0) / 21) = round(100 × 15.0 / 21) = round(71.4) = **71**
- **"M leveraged of A applicable": 13 fully leveraged of 21 applicable (15.0 weighted points → 71/100) — high band (70-84).**

Reading the 29 lost weighted points honestly (100 − 71): 1.5 of them are a single lib-side hole (alignment: one missed row costs a full point, and modloc compensates with ~70 hand-rolled lines); another full point (typed JSON) is a deliberate, defensible non-adoption. The modloc-authored residue that is purely actionable locally is the registration guard and two small partials.

## Gaps and opportunities

Ranked by impact × ease.

### 1. Per-column alignment in the dispatch layer — **FIX-IN-LIB** (highest impact)

- **What the lib offers:** nothing, today. `RenderOptions` is `{Title, Writer, ColorMode}` (go-output/render_tabledata.go:10-19); root's `Table` has no alignment fields (go-output/tabledata.go:18-25); the markdown CQRS `Config` embeds only `ColorConfig` (go-output/markdown/cqrs.go:13-21); the terminal wrapper's style function discards the column it is handed (`func(row, _ int)`, go-output/table/table.go:160) even though lipgloss's `StyleFunc` receives `(row, col)` and `lipgloss.Style.Align(...)` exists (verified via `go doc charm.land/lipgloss/v2.Style.Align`). The `Alignment` enum already exists but lives in the markdown train (go-output/markdown/markdown.go:23-37).
- **What modloc does instead:** pads every numeric cell by hand for the terminal (internal/render/render.go:172-218, with `headerWidths` at internal/render/render.go:210-218), and duplicates `markdown.Write`'s body to reach `SetAlign` (internal/render/render.go:66-75 vs go-output/markdown/cqrs.go:23-33). AGENTS.md:91-92 records both workarounds as forced ("go-output's terminal table exposes no alignment" — still true on v0.38.7, verified).
- **Impact of adopting:** modloc deletes ~70 lines of hand-rolled layout and renders all four tabular formats through the one `RenderTable` call; every fleet consumer with numeric columns gets right alignment instead of hand-padding or left-aligned numbers — go-output has 106 fleet consumers by go.mod count outside the repo itself (fleet grep 2026-12-15, go.mod scan over ~/projects), so this is the change that pays for the whole audit.
- **Concrete shape (illustrative, lib-side):**
  ```go
  // root: promote the enum next to RenderOptions
  type Alignment int // left/right/center; markdown keeps its alias
  type RenderOptions struct {
      Title      string
      Writer     io.Writer
      ColorMode  ColorMode
      Alignments []Alignment // per column; nil = all left
  }
  // table/table.go: honor the column the lipgloss callback already provides
  return func(row, col int) lipgloss.Style {
      style := baseStyleFor(row, col, useColor)
      if col < len(opts.Alignments) && opts.Alignments[col] == AlignRight {
          style = style.Align(lipgloss.Right)
      }
      return style
  }
  // markdown/registry.go + markdown/cqrs.go: feed opts into SetAlign
  for col, a := range opts.Alignments {
      mdTable.SetAlign(col, markdownAlign(a))
  }
  ```
  modloc's side then collapses to:
  ```go
  case OutputTable, OutputTSV, OutputCSV, OutputMarkdown:
      return output.RenderTable(table(reports, out), out.wireFormat(),
          output.RenderOptions{Writer: w, ColorMode: color, Alignments: alignmentsFor(out)})
  ```
  with `alignmentsFor` returning `AlignRight` for columns 2-6 on human formats, nil otherwise (today's internal/render/render.go:70-72,89-91 semantics, unchanged bytes).
- **Notes:** registry and CQRS dispatch are proven byte-identical paths (go-output/AGENTS.md:142), so routing markdown through the registry after this change cannot drift modloc's pinned markdown output (internal/render/write_test.go:109-158). File as one go-output issue covering root + table + markdown trains.

### 2. A spec that guards the load-bearing blank imports — **ADAPT-LOCAL**

- **What the lib offers:** `RegisteredTableMarshalFormats()` (go-output/render_tabledata.go:107-111) — the exact query that proves the blank imports took effect.
- **What modloc does instead:** nothing; the guarantee is two comments (internal/render/render.go:13,15). If a future import tidy drops a "unused" blank import, table/tsv/csv fail at runtime with `UnsupportedFormatError` wrapped as `write report: render table: ...` — and the TSV parity contract breaks with exit 1 rather than at a reviewable diff.
- **Impact:** converts a silent-contract failure into a failing spec; cost is one Describe block. Directly protects the project's most load-bearing invariant (AGENTS.md:68-73).
- **Concrete snippet (internal/render):**
  ```go
  var _ = Describe("format registration", func() {
      It("has a marshaler for every tabular wire format", func() {
          registered := output.RegisteredTableMarshalFormats()
          for _, out := range []render.Output{render.OutputTable, render.OutputTSV, render.OutputCSV} {
              Expect(registered).To(ContainElement(output.Format(out)))
          }
      })
  })
  ```
- Note `output.Format(render.OutputTSV)` is a legal same-underlying-type conversion (both `~string`), mirroring internal/render/format.go:106-108.

### 3. Replace the hand-rolled allowed-values join with `EnumAllowedStrings` — **NOT-WORTH** (borderline)

- **What the lib offers:** generic enum utilities in root since v0.18.0: `ParseEnum[T]`, `EnumAllowedStrings[T]`, `EnumAllowedValues[T]` (go-output/enum.go:10-54), used canonically by `ParseColorMode` (go-output/color.go:40-60).
- **What modloc does instead:** internal/render/format.go:50-66 — `Parse` validates via `slices.Contains` and builds the allowed list with an explicit loop + `strings.Join`.
- **Impact of adopting:** ~6 lines saved; error shape must stay compatible with pinned specs (internal/render/format_test.go:21-25 pins `ErrUnknownFormat` wrapping _and_ `ContainSubstring(render.Names())`), and `ParseEnum`'s `*ParseError` message ("invalid format: ... (allowed: ...)", go-output/enum.go:83-89) would double up modloc's own prefix — so only the `Names()` internals map cleanly onto `output.EnumAllowedStrings(AllFormats(), Format.String)`.
- **Why NOT-WORTH:** the win is one join loop; the fleet rule is not violated (modloc does not re-implement a _capability_, it formats its own domain enum's help text), and the error-message fit is worse than the hand-rolled version. Revisit if Gap 1 lands anyway and `format.go` is being touched.

### 4. Typed JSON/JSONL through serialization — **NOT-WORTH** today, **FIX-IN-LIB** rider

- **What the lib offers:** a genuinely matching typed-JSON path: serialization registers `RegisterUnknownRenderer(output.FormatJSON, renderJSONUnknown)` (go-output/serialization/json.go:21), whose body is `json.Marshal(v, Deterministic(true), WithIndent("  "))` + `WriteRendered` trailing newline (go-output/serialization/json.go:24-27, go-output/serialization/render.go:13-25) — for modloc's `[]row` this is **byte-identical** to `writeJSON` (internal/render/json.go:26-30; structs encode in field order; non-nil empty slice → `[]\n`, pinned internal/render/write_test.go:91-93). For JSONL, `serialization.NewJSONLWriter(w).Encode(r)` has the same `MarshalEncode` semantics as modloc's loop (go-output/serialization/jsonl.go:32-53 vs internal/render/json.go:34-45).
- **What modloc does instead:** 67 lines of stdlib `encoding/json/v2` plumbing (internal/render/json.go) — typed, contract-pinned, and dependency-clean.
- **Impact of adopting:** json.go shrinks to ~10 lines, but the blank serialization import pulls go-faster/yaml + go-toml/v2 into the binary's reachable set (they are init-referenced by the same package's registrations), and modloc would carry two JSON dialects for one output. modloc's data-format invariant ("exact numbers, no escape codes", internal/render/format.go:4-7) is served at least as well by the stdlib encoder it pins today.
- **Why NOT-WORTH:** dependency-minimal posture (STACK.md discipline) outweighs the deletion of already-tested code. **FIX-IN-LIB rider:** serialization registers unknown renderers for JSON, YAML, and TOML but not JSONL (go-output/serialization/jsonl.go:19-25) — the asymmetry is an oversight worth one line in the lib so the fleet gets `RenderUnknown(rows, FormatJSONL, opts)` symmetry; that would also make modloc's JSONL adoption a one-liner if it ever reconsiders. **RECONSIDER-WHEN:** serialization ships a JSON-only import path or the unknown-renderer family covers JSONL.

### 5. Markdown separator row one character narrower — **NOT-WORTH**

- **What the lib offers/does:** separator cells are `strings.Repeat("-", width+1)` (go-output/markdown/markdown.go:235) while content cells occupy `width+2` between pipes (one leading space + padding to `colWidths[i]-len(header)+1`, go-output/markdown/markdown.go:218). AGENTS.md:148-149's claim verified: valid GitHub-flavored Markdown, cosmetic only.
- **What modloc does instead:** accepts it; the quirk is pinned in modloc's own golden (internal/render/write_test.go:113: `|------|` under a 7-char column).
- **Impact of fixing in lib:** purely cosmetic alignment of raw-text views; the change rewrites every markdown golden across the fleet (modloc's write_test goldens, the lib's `markdown/testdata/*.golden`, and 106 consumers' snapshots). Churn exceeds benefit. Fold into Gap 1's markdown work only if the owner is already regenerating markdown goldens in the same release; do not spend a release on it.

### 6. Modernize construction (`TableBuilder`, `AddRowChecked`, validate the markdown path) — **NOT-WORTH**

- **What the lib offers:** the v0.30 CQRS builder `output.NewTableBuilder().SetHeaders(...).AddRow(...).SetFooter(...).Build()` (go-output/table_builder.go; go-output/AGENTS.md:138) and fail-fast `AddRowChecked` (go-output/tabledata.go:53-63).
- **What modloc does instead:** the legacy mutable trio (internal/render/render.go:80-103); `Validate()` runs implicitly for table/tsv/csv inside `RenderTable` (go-output/render_tabledata.go:51-53) but not on the markdown path (internal/render/render.go:66-75).
- **Impact:** zero behavior change — both construction paths produce the same `*Table`; the builder copies slices modloc never mutates; modloc's column count is compile-checked (internal/render/render.go:23-38) so `AddRowChecked` would never fire. Pure idiom modernization. Revisit opportunistically when Gap 1 collapses `table()`/`writeMarkdown` anyway.

## Submodule map

Latest local tags via `git tag --list | sort -V` (train prefixes), HEAD 7bbbba0, master == origin/master.

| module train          | latest local tag @ HEAD                                        | used by modloc?                                                | verdict                     | one-line reason                                                                                                                                |
| --------------------- | -------------------------------------------------------------- | -------------------------------------------------------------- | --------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| root (`go-output`)    | v0.38.7                                                        | direct                                                         | keep                        | `Table`, `RenderTable`, `RenderOptions`, `ColorMode`, `ParseColorMode`, `AllColorModes`, `WriteRenderedRawFrom`, `Format` — the whole backbone |
| bdd                   | bdd/v0.38.7                                                    | none                                                           | not applicable              | the lib's own Ginkgo suite; test-only module, no reusable surface                                                                              |
| d2                    | d2/v0.38.7                                                     | indirect (via cmdguard → samber-do-auditlog, not modloc code)  | not applicable              | D2 diagrams of line counts are not a contract                                                                                                  |
| daghtml               | daghtml/v0.38.7                                                | indirect (same transitive chain)                               | not applicable              | interactive SVG DAG visualization; modloc has no DAG                                                                                           |
| delimited             | delimited/v0.38.7                                              | **direct**                                                     | keep, load-bearing          | registers csv+tsv marshalers; the TSV parity contract renders through it (internal/render/render.go:13)                                        |
| escape                | escape/v0.38.7                                                 | indirect (markdown depends on it)                              | keep implicitly             | markdown cell escaping (`escape.MarkdownCell`, go-output/escape/escape.go:155) protects modloc's paths for free                                |
| examples              | examples/v0.23.2 (not release-tagged)                          | none                                                           | not applicable              | documentation binaries; intentionally excluded from release tagging (go-output/AGENTS.md:97)                                                   |
| graph                 | graph/v0.38.7                                                  | indirect (same transitive chain)                               | not applicable              | DOT/Mermaid; no graph data in a LOC report                                                                                                     |
| integration           | integration/v0.23.2 (not release-tagged)                       | none                                                           | not applicable              | the lib's cross-module tests; test-only                                                                                                        |
| markdown              | markdown/v0.38.7                                               | **direct**                                                     | keep, and push Gap 1        | the only train where modloc bypasses the registry, for the alignment hole                                                                      |
| markup                | markup/v0.38.7                                                 | indirect (same transitive chain)                               | not applicable              | HTML/XML/AsciiDoc; not among modloc's formats                                                                                                  |
| nom                   | nom/v0.38.7                                                    | none                                                           | not applicable              | NOM progress for long workflows; a scan is one subprocess                                                                                      |
| plantuml              | plantuml/v0.38.7                                               | indirect (same transitive chain)                               | not applicable              | PlantUML diagrams; same reason as graph                                                                                                        |
| serialization         | serialization/v0.38.7                                          | indirect (same transitive chain; modloc imports it not at all) | the one "could adopt" train | typed JSON via `RenderUnknown` is byte-identical to modloc's json.go, but dependency cost wins today (Gap 4)                                   |
| table                 | table/v0.38.7                                                  | **direct**                                                     | keep, and push Gap 1        | the terminal table; alignment is its only hole (go-output/table/table.go:160)                                                                  |
| testhelpers           | testhelpers/v0.38.7 tag; resolves at v0.38.5 in modloc's graph | indirect (markdown/delimited test dep)                         | not applicable              | `testing.T`-based asserts vs modloc's Ginkgo/Gomega; never links into modloc's binary                                                          |
| testhelpers/graphtest | testhelpers/graphtest/v0.38.7                                  | indirect (via testhelpers)                                     | not applicable              | graph fixtures; no graphs here                                                                                                                 |
| tree                  | tree/v0.38.7                                                   | indirect (same transitive chain)                               | not applicable              | ASCII hierarchies; a LOC report is flat                                                                                                        |

(The indirect entries `d2, daghtml, graph, markup, plantuml, serialization, tree` in modloc/go.mod come from `samber-do-auditlog` via cmdguard — verified with `go mod why -m`; they are a fleet sibling's usage visible in modloc's graph, not modloc's own.)

## Fleet argument

go-output has 106 fleet consumers (go.mod files outside the go-output repo itself; fleet grep 2026-12-15, go.mod scan over ~/projects), cmdguard/v5 alone has 70, and cmdguard's own module family (root + 6 submodules) consumes go-output — modloc's own `go mod why` proves the chain (`internal/cli` → `cmdguard/v5` → `samber-do-auditlog` → seven go-output trains). The owner's rule — no per-project re-implementation of shared capability — therefore cuts sharply along the lines this audit drew:

- **Belongs in the lib (every one of 106+ consumers benefits): Gap 1, alignment in the dispatch layer.** Right-aligned numbers in CLI tables are a universal need for exactly the kind of tool the fleet is (counters, auditors, reporters). Today every consumer with numeric columns either hand-pads like modloc (internal/render/render.go:172-218) or ships left-aligned numbers; the hole sits in three places at once (RenderOptions, table's discarded column, markdown's Config) and is fixed by one coordinated change across root + table + markdown. This is the canonical fleet fix: file/patch go-output, never fork the idea.
- **Belongs in the lib (small, symmetry): the JSONL unknown renderer** (Gap 4 rider) — JSON/YAML/TOML have one, JSONL does not; one registration line closes an inconsistency every future typed-JSONL consumer will trip over.
- **Modloc-local:** the registration-guard spec (Gap 2) — it encodes modloc's own invariant (which formats its contract promises), not a lib capability; the domain enum narrowing (internal/render/format.go:19-108) — modloc's 7-value `--format` surface is contract, not duplication; the TOTAL-row summation (internal/render/render.go:154-170) — domain arithmetic the lib rightly never does; the terminal auto-resolution (internal/render/format.go:88-98) — modloc's `auto` rule is domain policy the lib correctly does not own (its own auto is colors-only, go-output/color.go:65-77).
- **Correctly NOT in the lib, and not duplicated either:** thousands grouping via `go-humanize` (internal/render/render.go:145-151) — the fleet's shared dependency for this is go-humanize itself; adding number formatting to go-output would grow a string-cell rendering library into a formatting kitchen sink. Typed JSON stays stdlib per Gap 4: `encoding/json` _is_ the shared capability, maintained by Go.

## RECONSIDER-WHEN

- go-output ships per-column alignment in `RenderOptions` (or on `Table`/CQRS options) honored by both the table and markdown dispatch paths — modloc then deletes `alignNumbers`, `headerWidths`, and the `writeMarkdown` duplicate, and the verdict moves to very high (the single largest score driver, Gap 1).
- serialization registers a JSONL unknown renderer or splits a JSON-only import path — re-evaluate Gap 4; typed JSON through the lib becomes a clean one-line swap.
- modloc ever adds a format that renders hierarchies (per-module file trees) or dependency diagrams — the tree/graph/d2 trains stop being N/A and the utilization question reopens for them.
- a go-output release changes delimited's quoting or trailing-newline behavior — the TSV parity goldens (internal/cli/testdata/parity/) become the tripwire; with Gap 2's guard in place the failure is a spec, not a broken binary.

## Verify block

```bash
# --- versions and cleanliness ---
cd /home/lars/projects/modloc && git rev-parse HEAD && git status --porcelain
cd /home/lars/projects/go-output && git rev-parse HEAD && git branch --show-current \
  && git status --porcelain && git rev-parse origin/master

# --- tags, latest per train, delta since the pin ---
cd /home/lars/projects/go-output && git tag --list | sort -V | tail -25
for t in bdd d2 daghtml delimited escape examples graph integration markdown markup \
         nom plantuml serialization table testhelpers tree tui; do
  echo "$t: $(git tag --list "$t/*" | sort -V | tail -1)"
done
git tag --list 'testhelpers/graphtest/*' | sort -V | tail -2
git log v0.38.7..HEAD --oneline | wc -l
git log v0.38.7..HEAD --oneline | grep -v 'chore: auto-commit'

# --- modloc usage sites and deps ---
rg -n 'go-output' /home/lars/projects/modloc --type go
cd /home/lars/projects/modloc && go list -m all | grep 'go-output'
go mod why -m github.com/larsartmann/go-output/serialization
go mod graph | grep -E 'go-output/.*@v0.38.7 github.com/larsartmann/go-output@v0.38.5' | head

# --- published pin lags sibling pins (v0.38.5 inside v0.38.7) ---
go mod download -json github.com/larsartmann/go-output/markdown | grep '"GoMod"'
grep testhelpers "$(go env GOMODCACHE)/cache/download/github.com/larsartmann/go-output/markdown/@v/v0.38.7.mod"

# --- lib-side evidence: alignment hole, separator width, registry, typed JSON ---
cd /home/lars/projects/go-output \
  && grep -n 'func(row, _ int)' table/table.go \
  && grep -n 'Repeat("-"' markdown/markdown.go \
  && grep -n 'RenderOptions struct' -A 9 render_tabledata.go \
  && grep -rn 'RegisterUnknownRenderer\|RegisterTableMarshaler' --include='*.go' . | grep -v _test \
  && sed -n '14,30p' serialization/json.go \
  && sed -n '225,243p' markdown/markdown.go \
  && go doc charm.land/lipgloss/v2.Style.Align

# --- parity goldens (TSV contract) ---
ls /home/lars/projects/modloc/internal/cli/testdata/parity/ \
  && head -2 /home/lars/projects/modloc/internal/cli/testdata/parity/go.tsv \
  && rg -n 'parity' /home/lars/projects/modloc/internal/cli/binary_test.go
```

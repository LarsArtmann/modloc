<!-- Title: Per-column alignment through RenderTable — RenderOptions.Alignments (table + markdown) -->

**TL;DR:** The terminal table's style function already receives the column and drops it (`table/table.go:160`), and the markdown train already has the alignment enum plus `SetAlign` (`markdown/markdown.go:23,93`) — only the dispatch layer cannot carry per-column alignment. The ask: `RenderOptions.Alignments []Alignment`, honored by the table and markdown marshalers.

## Problem

Verified on master `7bbbba0` (2026-12-12, current HEAD) — line numbers pinned to that ref; the load-bearing lines are identical at v0.38.7 (latest tag), which is what my project pins.

`RenderOptions` is `{Title, Writer, ColorMode}` (`render_tabledata.go:10-19`) — no per-column field. The dispatch itself is fine: `RenderTable` already passes `opts` into every registered marshaler (`render_tabledata.go:22,59-61`), so the plumbing exists and only the field is missing.

The terminal train's style function takes the column and discards it:

```go
// table/table.go:156-160 (ref 7bbbba0, identical at v0.38.7)
func (t *Table) buildStyleFunc(footerRow int) func(row, col int) lipgloss.Style {
	useColor := t.colorMode.ShouldColor()
	baseStyle := lipgloss.NewStyle().Padding(0, 1)

	return func(row, _ int) lipgloss.Style {
```

lipgloss hands the style function `(row, col)` and `lipgloss.Style.Align` exists (`charm.land/lipgloss/v2 v2.0.6`, checked via `go doc`) — the information is already there and dropped one line into the body.

The markdown train has the full mechanism: exported enum type and constants (`markdown/markdown.go:22-30` — `type Alignment int`, `AlignLeft/AlignRight/AlignCenter`) and `SetAlign(col int, alignment Alignment)` (`markdown/markdown.go:93-99`). None of it is reachable through dispatch:

- root cannot use the submodule's enum — `markdown` imports root, so the enum cannot appear in `RenderOptions` from where it lives today
- the registered marshaler never calls `SetAlign`: `renderMarkdownTable` honors `opts.Title` and `opts.ColorMode`, then builds `NewMarkdownTableFromTable(data)`, whose columns all default to left (`markdown/registry.go:17-39`, `markdown/markdown.go:81-87`)
- the CQRS `Write` path has the same hole — `Config` embeds only `ColorConfig` (`markdown/cqrs.go:13-15`)

I grepped the module for `Alignment`/`Alignments`: the only code hits are inside the markdown train. Dispatch-level alignment does not exist anywhere in root.

## What this costs consumers

Concrete case — modloc (LOC-count CLI, four tabular formats, numeric columns right-aligned by contract). To get right alignment it duplicates the markdown train's writer body to reach `SetAlign`:

```go
// modloc internal/render/render.go:66-75 — body copied from
// go-output/markdown/cqrs.go:23-33 plus the SetAlign loop
md := markdown.NewMarkdownTableFromTable(data)
md.SetColorMode(color)

for column := firstNumberColumn; column < columnCount; column++ {
	md.SetAlign(column, markdown.AlignRight)
}
```

…plus ~70 hand-rolled lines for the terminal side: `alignNumbers` and `headerWidths` (`render.go:172-218`) left-pad every numeric cell by hand because the style function will not. modloc's own AGENTS.md records both workarounds as forced: "go-output's terminal table exposes no alignment."

go-output has 106 consumers by go.mod count outside the repo (fleet scan 2026-12-15). Every one of them with numeric columns is in the same position: left-aligned numbers, a duplicated writer body, or string padding.

## Proposal

One field, the enum promoted to root, two marshalers honoring it:

```go
// render_tabledata.go — enum next to RenderOptions; markdown keeps its
// Alignment type (same values) or aliases the root one
type Alignment int

const (
	AlignLeft Alignment = iota
	AlignRight
	AlignCenter
)

type RenderOptions struct {
	Title      string
	Writer     io.Writer
	ColorMode  ColorMode
	Alignments []Alignment // per column; nil = today's output
}
```

- table train: carry the alignments on the wrapper `Table` (same pattern as `colorMode`) and use the column `buildStyleFunc` already receives — `style.Align(lipgloss.Right)` when `Alignments[col] == AlignRight`. Either emit marks on the style function or thread it however the wrapper prefers — the seam is that dropped `col`.
- markdown train: `renderMarkdownTable` loops `opts.Alignments` into the existing `mdTable.SetAlign` (`markdown/registry.go:30-33`). `TableMarshaler` already receives `opts` (`render_tabledata.go:22`), so no marshaler signature changes.

`nil` stays byte-identical: the lipgloss table is left-aligned by default and markdown defaults every column to left (`markdown/markdown.go:81-87`), so existing output does not move for anyone who does not opt in.

## Why the alternatives don't work

- **Per-train direct calls** — construct `markdown.NewMarkdownTableFromTable` yourself and call `SetAlign`. Forces every consumer to duplicate the train's writer body; that is exactly what modloc had to copy (`render.go:66-75` vs `markdown/cqrs.go:23-33`), and it bypasses the registry dispatch that keeps formats interchangeable behind one `RenderTable` call.
- **Hand-padding terminal cells** — fights the library's own layout. The style function already pads every cell (`table/table.go:158`), so consumers re-derive column widths (`render.go:208-218`) to pre-pad strings the table then pads again. The width knowledge belongs to the table; every consumer re-implements it.
- **`SetAlign` as-is** — exists, but reachable only by constructing a `MarkdownTable` directly. `RenderOptions` — the one struct every dispatch caller already holds — cannot express alignment, and the enum cannot even be named from root without the import cycle.

💘 Generated with Crush

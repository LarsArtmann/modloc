<!-- Title: Markdown separator row one character narrower than its left-aligned columns -->

**TL;DR:** The markdown separator row writes `width+1` dashes per column while every content cell occupies `width+2` between the pipes — left-aligned columns (the default) end one character short, so raw-text tables look ragged. The ask: make the separator cell span `width+2` exactly — `width+2-len(prefix)-len(suffix)` dashes, so the `:` alignment markers keep their slot.

## Problem

Verified at master `7bbbba0` (2026-12-16) — line numbers pinned to that ref; the two lines are identical at v0.38.7 (latest tag), which is what my project pins. Content cells pad to the column width plus one space on each side:

```go
// markdown/markdown.go:218 (writeHeader) — the leading space is written
// separately; this padding fills to colWidths[i] and leaves one trailing space
b.WriteString(strings.Repeat(" ", colWidths[i]-len(header)+1))
```

Same `width+2` for data/footer cells in `writeSingleRow`/`writeCell` (`markdown/markdown.go:274-310`, cell padded right to `width` at `:308`). The separator cell only writes `width+1` dashes:

```go
// markdown/markdown.go:235 (writeSeparator)
b.WriteString(strings.Repeat("-", width+1))
```

Net effect per alignment: left (default) → separator `width+1` vs cells `width+2`, one short; right → `width+1` dashes + `:` = `width+2`, exact only because the marker lands in the missing slot; center → `:` + dashes + `:` = `width+3`, one over.

## Repro

Consumer table rendered by go-output v0.38.7 (modloc, github.com/larsartmann/modloc — LOC-count CLI):

```
| repo  | module       | files | code  | comment | blank | lines |
|------|-------------|------:|------:|--------:|------:|------:|
```

`repo` (width 5): content cells ` repo  ` = 7 chars, separator `------` = 6. `files` (width 5, right-aligned): `------:` = 7 — matches, per the marker-slot accident. Valid GFM either way; cosmetic only (modloc's AGENTS.md records it as a known lib quirk).

## Fix

In `writeSeparator`, size the dashes to the cell, not the column plus an extra:

```go
b.WriteString(strings.Repeat("-", width+2-len(prefix)-len(suffix)))
```

Left becomes `width+2` (aligned with the cells), center drops from `width+3` to `width+2`, right stays `width+2`. This rewrites every markdown golden containing a left-aligned separator — cosmetic churn only.

Related: #39 — that one routes per-column alignment through dispatch; this is the width math on the separator path that already exists.

💘 Generated with Crush

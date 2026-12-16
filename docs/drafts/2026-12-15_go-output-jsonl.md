## TL;DR

The typed render path (`output.RenderUnknown`) renders `json`, `yaml` and `toml`, but for `jsonl` it returns `render table data: format "jsonl" not supported` — no unknown-renderer is registered for it. Ask: register a JSONL unknown-renderer (one JSON object per line) for parity with its three siblings.

## Problem

`serialization` registers one unknown-renderer per data format in `init()` — except JSONL (verified at ref `7bbbba0`, identical line numbers at `serialization/v0.38.7`):

```go
// serialization/json.go:21
output.RegisterUnknownRenderer(output.FormatJSON, renderJSONUnknown)
// serialization/yaml.go:21
output.RegisterUnknownRenderer(output.FormatYAML, renderYAMLUnknown)
// serialization/toml.go:21
output.RegisterUnknownRenderer(output.FormatTOML, renderTOMLUnknown)
// serialization/jsonl.go:20-23 — no RegisterUnknownRenderer call:
func init() {
	output.RegisterFormatShapes(output.FormatJSONL, output.ShapeTable)
	output.RegisterTableMarshaler(output.FormatJSONL, renderJSONLTable)
}
```

`jsonl` itself is a first-class format (`format.go:20` declares `FormatJSONL Format = "jsonl"`, `shape.go:85` registers `ShapeTable`), but `RenderUnknown` dispatches only through the unknown-renderer registry (`render_tabledata.go:94-104`):

```go
if m, ok := getUnknownRenderer(format); ok {
	return m(w, data, opts)
}
return &UnsupportedFormatError{Format: format} // jsonl always lands here
```

Repro (go-output v0.38.7, same at ref `7bbbba0`):

```go
var buf bytes.Buffer
err := output.RenderUnknown(rows, output.FormatJSONL, output.RenderOptions{Writer: &buf})
// err: render table data: format "jsonl" not supported (render_tabledata.go:72)
// the identical call with output.FormatJSON renders an indented document
```

`rows` is any typed slice; `output.RegisteredUnknownFormats()` (`render_tabledata.go:112-115`) confirms the gap: json, yaml, toml — no jsonl.

## Proposed change

One registration in `serialization/jsonl.go`'s `init()` plus a renderer following `renderJSONUnknown`'s shape (`serialization/json.go:24-28`), except each element becomes one line instead of an indented document. The per-row style already exists in the same file (`marshalJSONLRows`, `serialization/jsonl.go:105-118`: `json.Marshal(row, json.Deterministic(true))` + `\n`):

```go
output.RegisterUnknownRenderer(output.FormatJSONL, renderJSONLUnknown)
```

Slice data → one marshaled element per line; non-slice data → a single line. Either way `Deterministic(true)` and no indent — that is what makes it JSONL rather than JSON.

## Why not fix it consumer-side

I maintain [modloc](https://github.com/LarsArtmann/modloc), pinned to go-output v0.38.7. Its `--format` flag rides one dispatch path; typed jsonl today means a per-format writer next to the lib calls (`internal/render/json.go:34-45`). Every consumer wanting `RenderUnknown(rows, FormatJSONL, opts)` symmetry re-implements that loop — exactly what the registry exists to avoid. The table-marshaler path (`RegisterTableMarshaler`, `serialization/jsonl.go:22`) only takes `*output.Table`, so it cannot serve typed `any` data.

💘 Generated with Crush

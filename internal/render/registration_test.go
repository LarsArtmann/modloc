package render_test

import (
	"bytes"

	. "github.com/onsi/ginkgo/v2"
	. "github.com/onsi/gomega"

	"github.com/larsartmann/go-output"

	"github.com/larsartmann/modloc/internal/loc"
	"github.com/larsartmann/modloc/internal/render"
)

// go-output's root module registers no formats: table, tsv and csv exist only
// once their packages are imported, which render.go does with two blank
// imports that look unused to a reader or an import cleanup. Losing one does
// not break the build, it breaks every modloc run at write time. These specs
// go through the same Write dispatch the CLI uses, so a format that lost its
// registration fails here, by name, instead of in the binary. The spec files
// themselves must keep importing none of the format packages: registration
// arriving through a test import would satisfy this spec while the binary
// stays broken.
var _ = Describe("render format registration", func() {
	DescribeTable("dispatches every supported format after blank-import activation",
		func(out render.Output) {
			var buf bytes.Buffer

			Expect(render.Write(&buf, []loc.Report{service()}, out, output.ColorModeNever)).To(Succeed())
			Expect(buf.String()).NotTo(BeEmpty())
		},
		Entry("table", render.OutputTable),
		Entry("tsv", render.OutputTSV),
		Entry("csv", render.OutputCSV),
		Entry("json", render.OutputJSON),
		Entry("jsonl", render.OutputJSONL),
		Entry("markdown", render.OutputMarkdown),
	)
})

package cli

import (
	"os"
	"testing"

	. "github.com/onsi/ginkgo/v2"
	. "github.com/onsi/gomega"
)

// TestCliInternals runs the white-box specs below as their own binary:
// the package's public specs live in package cli_test next door.
func TestCliInternals(t *testing.T) {
	t.Parallel()

	RegisterFailHandler(Fail)
	RunSpecs(t, "modloc Command Line Internals Suite")
}

// The specs here are white-box on purpose: the branches they cover are the
// defensive error paths of pure helpers that the public CLI cannot reach
// (cmdguard validates the enums before parseOptions ever runs). Run's and
// Build's construction-error branches stay uncovered by design: their inputs
// are consts, so no test can make them fail without changing production code.
var _ = Describe("defensive helper branches", func() {
	Describe("parseOptions", func() {
		DescribeTable("names the flag whose value cmdguard's enum check would have caught",
			func(cfg Config, flag string) {
				_, err := parseOptions(&cfg, false)
				Expect(err).To(MatchError(ContainSubstring(flag)))
			},
			Entry("an unknown language", Config{Language: "xx", Format: "auto", Color: "auto"}, "--language:"),
			Entry("an unknown format", Config{Language: "go", Format: "xx", Color: "auto"}, "--format:"),
			Entry("an unknown color mode", Config{Language: "go", Format: "auto", Color: "xx"}, "--color:"),
		)

		It("resolves the auto format against the terminal answer", func() {
			options, err := parseOptions(&Config{Language: "go", Format: "auto", Color: "never"}, true)
			Expect(err).NotTo(HaveOccurred())
			Expect(options.output).To(BeEquivalentTo("table"))
		})
	})

	Describe("isTerminal", func() {
		It("answers false for a file it cannot stat", func() {
			path := GinkgoT().TempDir() + "/closed"
			file, err := os.Create(path)
			Expect(err).NotTo(HaveOccurred())
			Expect(file.Close()).To(Succeed())

			Expect(isTerminal(file)).To(BeFalse())
		})
	})
})

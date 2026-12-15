#!/usr/bin/env python3
"""Citation sweep for docs/review/libs: every path:line cite must exist.

Resolves each citation against, in order: an absolute path, the app repo
(modloc), a `<lib>/`-prefixed checkout (cmdguard/, go-output/), then a
recursive basename search inside the app repo (unique basename only).
En-dashes in ranges are normalized before matching. Exit 0 is the ship
gate; run --self-test in the same command chain after every edit.
"""

from __future__ import annotations

import argparse
import re
import sys
import tempfile
from pathlib import Path

EXTENSIONS = (
    "go",
    "md",
    "json",
    "templ",
    "nix",
    "sh",
    "yml",
    "yaml",
    "toml",
    "txt",
)

CITATION = re.compile(
    r"(?:^|[^\w/.\-])"
    r"([\w./\-]+\.(" + "|".join(EXTENSIONS) + r"))"
    r":(\d+)(?:[-](\d+))?"
)

EN_DASHES = str.maketrans({"–": "-", "—": "-"})


def find_citations(text: str) -> list[tuple[str, int, int | None]]:
    normalized = text.translate(EN_DASHES)
    found = []
    for match in CITATION.finditer(normalized):
        path = match.group(1)
        if "//" in path:
            continue
        start = int(match.group(3))
        end = int(match.group(4)) if match.group(4) else None
        found.append((path, start, end))
    return found


class Resolver:
    def __init__(self, app: Path, libs: dict[str, Path]):
        self.app = app
        self.libs = libs

    def resolve(self, cite: str) -> Path | None:
        candidate = Path(cite)
        if candidate.is_absolute() and candidate.exists():
            return candidate
        if (self.app / candidate).exists():
            return self.app / candidate
        for prefix, root in self.libs.items():
            marked = prefix + "/"
            if cite.startswith(marked):
                return root / candidate.relative_to(marked)
        return None

    def resolve_basename(self, cite: str) -> tuple[Path | None, int]:
        matches = sorted(
            p
            for p in self.app.rglob("*")
            if p.is_file()
            and p.relative_to(self.app).as_posix().endswith("/" + cite)
        )
        if len(matches) == 1:
            return matches[0], 1
        return None, len(matches)


def check_report(report: Path, resolver: Resolver) -> list[str]:
    problems: list[str] = []
    text = report.read_text(encoding="utf-8")
    for cite, start, end in find_citations(text):
        path = resolver.resolve(cite)
        ambiguous = 0
        if path is None:
            path, ambiguous = resolver.resolve_basename(cite)
            if path is None:
                if ambiguous > 1:
                    problems.append(
                        f"{report.name}: ambiguous basename cite '{cite}' "
                        f"matches {ambiguous} files; qualify it"
                    )
                else:
                    problems.append(f"{report.name}: missing file for cite '{cite}'")
                continue
        if not path.is_file():
            problems.append(f"{report.name}: cite '{cite}' is not a file ({path})")
            continue
        content = path.read_text(encoding="utf-8", errors="replace")
        line_count = content.count("\n") + (
            0 if content.endswith("\n") else 1
        )
        upper = end if end is not None else start
        if end is not None and end < start:
            problems.append(f"{report.name}: reversed range in cite '{cite}'")
        if line_count < upper:
            problems.append(
                f"{report.name}: cite '{cite}' needs line {upper} "
                f"but {path} has {line_count} lines"
            )
    return problems


def run(app: Path, libs: dict[str, Path], reports: list[Path]) -> int:
    resolver = Resolver(app, libs)
    all_problems: list[str] = []
    for report in reports:
        all_problems.extend(check_report(report, resolver))
    for problem in all_problems:
        print(problem)
    if all_problems:
        print(f"citation-sweep: {len(all_problems)} problem(s)")
        return 1
    print(f"citation-sweep: ok ({len(reports)} report(s))")
    return 0


def self_test() -> int:
    with tempfile.TemporaryDirectory(prefix="citation-sweep-selftest") as tmp:
        root = Path(tmp)
        app = root / "app"
        libs_root = root / "libs"
        cmdguard = libs_root / "cmdguard"
        go_output = libs_root / "go-output"
        for directory in (
            app / "src",
            app / "src" / "sub",
            app / "src" / "other",
            cmdguard / "pkg",
            go_output / "table",
        ):
            directory.mkdir(parents=True)

        def put(path: Path, lines: int) -> None:
            path.write_text("".join(f"line {i + 1}\n" for i in range(lines)))

        put(app / "src" / "dep.go", 20)
        put(app / "src" / "sub" / "nested.go", 25)
        put(app / "src" / "other" / "nested.go", 25)
        put(cmdguard / "pkg" / "cli.go", 30)
        put(go_output / "table" / "table.go", 15)

        good = root / "report-good.md"
        good.write_text(
            "See src/dep.go:5 and src/dep.go:5-8.\n"
            "Cross-repo: cmdguard/pkg/cli.go:10 and go-output/table/table.go:3-7.\n"
            "En-dash range: go-output/table/table.go:3–7 must match the hyphen form.\n"
            "Absolute: " + str(app / "src" / "dep.go") + ":1.\n"
            "Unique basename: sub/nested.go:2.\n"
            "Not a citation: `go test ./...` and https://example.com/x.md:9 stay out.\n",
            encoding="utf-8",
        )
        if run(app, {"cmdguard": cmdguard, "go-output": go_output}, [good]) != 0:
            print("self-test: good report failed")
            return 1

        bad = root / "report-bad.md"
        bad.write_text(
            "Missing: src/ghost.go:1.\n"
            "Out of range: src/dep.go:99.\n"
            "Ambiguous: nested.go:1.\n"
            "Lib-missing: cmdguard/pkg/nope.go:1.\n",
            encoding="utf-8",
        )
        if run(app, {"cmdguard": cmdguard, "go-output": go_output}, [bad]) == 0:
            print("self-test: bad report passed")
            return 1

    print("self-test: ok")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.strip())
    parser.add_argument(
        "reports",
        nargs="*",
        type=Path,
        help="markdown reports to sweep",
    )
    parser.add_argument(
        "--app",
        type=Path,
        default=Path.cwd(),
        help="the consuming repo (default: cwd)",
    )
    parser.add_argument(
        "--lib",
        action="append",
        default=[],
        metavar="NAME=PATH",
        help="library checkout, repeatable (e.g. --lib cmdguard=~/projects/cmdguard)",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="run hermetic probes and exit",
    )
    args = parser.parse_args()

    if args.self_test:
        return self_test()
    if not args.reports:
        parser.error("give at least one report (or --self-test)")

    libs: dict[str, Path] = {}
    for entry in args.lib:
        name, _, path = entry.partition("=")
        if not name or not path:
            parser.error(f"--lib wants NAME=PATH, got {entry!r}")
        libs[name] = Path(path).expanduser().resolve()

    return run(args.app.resolve(), libs, [p for p in args.reports])


if __name__ == "__main__":
    sys.exit(main())

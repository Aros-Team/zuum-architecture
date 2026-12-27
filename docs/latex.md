# LaTeX documentation pipeline

The architecture PDF is generated from the structured YAML model. The YAML files
and Markdown ADRs are the source of truth; LaTeX only handles presentation.
`scripts/build_docs.py` renders deterministic LaTeX fragments from the model and
compiles them with LuaLaTeX and biblatex/biber.

## Pipeline at a glance

```text
architecture.yaml + model/*.yaml + decisions/*.md
        |
        v
scripts/build_docs.py  -->  documentation/latex/generated/*.tex
        |
        v
documentation/latex/main.tex + chapters/*.tex + references.bib
        |
        v  latexmk -lualatex ... (biber runs automatically)
documentation/latex/build/architecture.pdf
```

Run from the repository root:

```bash
python scripts/build_docs.py
```

The compiled PDF is written to `documentation/latex/build/architecture.pdf`.
Exit code `0` means the fragments were generated and, unless `--skip-compile` was
passed, the PDF was built successfully. On failure the script prints a clear
diagnostic, the tail of the latexmk output and the relevant LaTeX errors, and
exits non-zero.

## Requirements

### Python

- Python 3.10 or newer (tested with 3.12 and newer).
- PyYAML 6.0 or newer (`pip install PyYAML`, or `pip install -r requirements-dev.txt`).

The script uses only the Python standard library and PyYAML.

### TeX toolchain

- LuaLaTeX (`lualatex` from `texlive-luatex`).
- `latexmk` (automates LuaLaTeX passes and biber).
- `biber` (bibliography backend for biblatex; installed by `texlive-bibtex-extra` on Debian/Ubuntu).
- Latin Modern OpenType fonts (`lmodern`, `fonts-lmodern` on Debian/Ubuntu).

LaTeX packages used by the static sources (all from TeX Live):

| Package | Purpose | Debian/Ubuntu collection |
| --- | --- | --- |
| `fontspec` | Latin Modern OpenType fonts with LuaLaTeX | `texlive-luatex` / `texlive-latex-recommended` |
| `geometry`, `fancyhdr`, `titlesec`, `enumitem`, `caption`, `needspace` | Page layout, headers, headings, lists, captions | `texlive-latex-extra` |
| `microtype` | Typographic refinements | `texlive-latex-recommended` |
| `xcolor`, `colortbl`, `graphicx`, `array`, `tabularx` | Colour, graphics, tables | `texlive-latex-recommended` / `texlive-latex-extra` |
| `booktabs`, `longtable` | Professional table rules and multi-page tables | `texlive-latex-recommended` / `texlive-latex-extra` |
| `tikz` (libraries `arrows.meta`, `positioning`, `calc`, `backgrounds`) | Module diagram | `texlive-pictures` |
| `adjustbox` | Scales large diagrams to fit the page | `texlive-latex-extra` |
| `csquotes`, `biblatex` | Quotations and bibliography | `texlive-latex-extra`, `texlive-bibtex-extra` |
| `hyperref` | Links, PDF metadata, bookmarks | `texlive-latex-base` / `texlive-latex-recommended` |

A Debian/Ubuntu installation of the toolchain (the same set used by the GitHub
Actions workflows) is:

```bash
sudo apt-get update
sudo apt-get install -y \
  latexmk biber \
  texlive-luatex texlive-bibtex-extra texlive-latex-extra \
  texlive-pictures texlive-plain-generic texlive-fonts-recommended \
  texlive-lang-spanish lmodern fonts-lmodern fonts-texgyre
```

`texlive-lang-spanish` is not required by the English template text; it is
installed in CI to hyphenate Spanish ADR content correctly. If you add content
in another language, install the matching `texlive-lang-*` package and configure
language settings in `documentation/latex/main.tex`.

`build_docs.py` checks that `latexmk`, `lualatex` and `biber` are executable and
that the required `.sty` files can be found by `kpsewhich` before compiling. If
something is missing it stops with a message naming the missing tools or
packages; it does not leave a partial PDF as the result.

### Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt   # or: pip install PyYAML
python scripts/build_docs.py
```

If the TeX toolchain is not available, fragments can still be generated for
inspection or testing:

```bash
python scripts/build_docs.py --skip-compile
```

## Command-line options

| Option | Effect |
| --- | --- |
| `--skip-compile` | Generate `documentation/latex/generated/*.tex` only; do not run latexmk. |
| `--root PATH` | Repository root containing `architecture.yaml` (default: parent directory of `scripts/`). |
| `--clean-generated` | Delete existing `generated/*.tex` fragments before regenerating. |

The default output paths are always relative to the repository root, so
`python scripts/build_docs.py` works both from the repository root and from any
other directory.

### Reproducible dates

The document generation date is taken from, in order:

1. `ARCH_DOCS_DATE` (for example `2026-12-27`) if set;
2. `SOURCE_DATE_EPOCH` (Unix timestamp, converted to UTC) if set;
3. the current UTC date otherwise.

With `SOURCE_DATE_EPOCH` set, LuaTeX also receives the standard reproducible
build timestamp. Generated fragments are deterministic for a fixed model and
date; do not rely on byte-identical PDFs across different dates or TeX Live
versions, because font subsetting and PDF metadata can differ between TeX
releases.

## Generated versus static files

### Generated (git-ignored, never edit by hand)

`scripts/build_docs.py` writes these files into
`documentation/latex/generated/`:

| Fragment | Contents |
| --- | --- |
| `metadata.tex` | `\ArchSystemName`, `\ArchSystemId`, `\ArchSpecVersion`, `\ArchDescription`, `\ArchBuildDate` macros. |
| `model.tex` | Model inventory table (source file, schema version, declared contents). |
| `system.tex` | System identity, actors (stakeholders) and external systems tables. |
| `modules.tex` | Modules and declared relations tables. |
| `layers.tex` | Layers ordered by `order` and the modules assigned to each layer. |
| `interfaces.tex` | Interfaces table and interface source-of-truth references with availability at build time. |
| `deployment.tex` | Environments, deployment components and Terraform references. |
| `policies.tex` | Policy rules and verification parameters tables. |
| `identification.tex` | Excluded paths and module/layer identification conventions. |
| `diagram-modules.tex` | TikZ module diagram grouped by layer. |
| `adrs.tex` | ADR index table, metadata blocks and rendered ADR bodies. |

`documentation/latex/build/` holds all compilation output (`architecture.pdf`,
auxiliary files and logs) and is also git-ignored. The root `.gitignore` covers
both directories.

### Static (tracked in git)

| Path | Role |
| --- | --- |
| `documentation/latex/main.tex` | Preamble, packages, styling, cover page and chapter order. |
| `documentation/latex/chapters/01-purpose-scope.tex` ... `09-glossary-references.tex` | Static chapter wrappers with framing prose and `\input{generated/...}` for model data. |
| `documentation/latex/references.bib` | Bibliography entries cited from the chapters. |
| `documentation/latex/assets/` | Optional static assets (logos, images); currently only a placeholder README. |
| `documentation/latex/diagrams/` | Optional hand-authored TikZ diagrams; the module diagram is generated. |
| `documentation/latex/generated/` and `documentation/latex/build/` | Ignored outputs, created by the build. |

Static chapters deliberately contain no model data: names, IDs, relations,
interfaces, rules and ADR bodies only come from generated fragments. Static
text provides explanation, standard references and cross-references to
generated tables and figures.

## Document structure

The PDF opens with a cover page and lists of contents, tables and figures, then:

1. Purpose, Scope and Document Control (includes the generated model inventory).
2. Stakeholders, Concerns and System Context (actors from `system.yaml` are treated as primary stakeholders).
3. Modules and Relations (includes the generated module diagram).
4. Architectural Layers.
5. Interfaces and Source-of-Truth References (includes identification conventions).
6. Deployment and Infrastructure References.
7. Policies and Verification Rules.
8. Architecture Decisions (generated ADR index and records).
9. Glossary, Limitations and References.
10. Bibliography generated by biblatex/biber.

ISO/IEC/IEEE 42010:2022 concepts (stakeholders, concerns, context, views,
correspondences, rationale) organize the document. C4 and arc42 are used as
reference material, and ISO/IEC 25010:2023, IEEE 1016-2009, Nygard's ADR
practice and MADR are cited. The document does not claim certification or full
conformance with any standard.

## Adding or changing content

### Model data

Edit `architecture.yaml`, the referenced `model/*.yaml` files or the Markdown
files in `decisions/`, then rerun `python scripts/build_docs.py`. Do not edit
files under `generated/`; they are overwritten on every run. If a model file
referenced by `architecture.yaml` is missing, the build stops with an error. If
`architecture.yaml` omits an optional model file, that section renders empty
tables and the build prints a warning.

### ADRs

Every `*.md` file in the decisions directory is rendered, except
`ADR-template.md` (case-insensitive), which is listed as an excluded template.
The minimal expected format is:

```markdown
# ADR-0001: Short title

- **Estado:** Aceptado
- **Fecha de creación:** 27-12-2026
- **Responsable de la decisión:** Architecture team

## Contexto

Text, **bold**, `code`, bullet lists and numbered lists.

## Decisión

...
```

Metadata bullets are the consecutive `- **Key:** Value` lines directly after the
H1 title. `Estado`/`Status` and approval/creation dates feed the ADR index table.
Rendered Markdown support is intentionally limited to headings, paragraphs,
bullet and numbered lists, bold, inline code, simple links, fenced code blocks
and horizontal-rule-free prose. Other Markdown extensions are rendered as plain
text; mention this in review if richer formatting is needed.

### Adding a chapter or a table

1. Add the generated fragment in `scripts/build_docs.py` (for example
   `generate_risks()` writing `risks.tex`) and call it from `DocBuilder.generate()`.
2. Add a static wrapper in `documentation/latex/chapters/` that explains the
   section and inputs the fragment, for example:

   ```latex
   \chapter{Risks and Mitigations}\label{ch:risks}
   ...
   \input{generated/risks.tex}
   ```

3. Register the wrapper in `documentation/latex/main.tex` with `\input{chapters/...}`.
4. Use `longtable()` from `build_docs.py` for generated tables so widths adapt to
   the text block and labels exist even when the model is empty. Reference the
   fragment's labels from static prose with `Table~\ref{tab:...}` or
   `Figure~\ref{fig:...}`.

Keep the one-topic-per-file rule: one chapter wrapper per topic, one generated
fragment per model area.

### Adding or editing diagrams

The module diagram in `generated/diagram-modules.tex` is generated from
`modules.yaml` (module nodes, bands by layer order, relations as arrows, legend,
and an `adjustbox` limit so large diagrams scale to the page). It always emits a
figure with label `fig:module-diagram`, even when no modules or relations are
declared.

For hand-authored diagrams, create a `.tex` file under
`documentation/latex/diagrams/` containing a `tikzpicture` (and, if desired, a
`figure` environment with `\caption` and `\label`), then `\input{diagrams/name}`
from a static chapter. Reference it with `Figure~\ref{fig:your-label}` and cite it
from related chapters. Keep diagram sources small and commit them; avoid
embedding model data in hand-authored diagrams that will drift.

### Bibliography and packages

Add citations to `documentation/latex/references.bib` and cite them with
`\cite{key}`. `latexmk` runs `biber` automatically when `references.bib` changes.
If you add a LaTeX package, add it to the package table above and to the CI and
release workflow installation lists (`.github/workflows/docs.yml` and
`.github/workflows/release-assets.yml`).

## Escaping and layout safeguards

- All YAML and Markdown values are escaped before being emitted into LaTeX
  (`& % $ # _ { } ~ ^ \`). Identifiers and paths allow line breaks after `/`,
  `.`, `_` and `-` so narrow table columns do not overflow.
- Generated tables use `longtable` with wrapping ragged-right columns whose
  widths are fractions of `\linewidth`, so they fit the text block and break
  across pages with repeated headers.
- Generated fragments and static chapters cross-reference tables, figures and
  chapters with `\label`/`\ref`. Build labels are emitted even for empty models
  so cross-references never dangle.
- A successful compile is checked for overfull boxes and the build prints a
  warning if any are found; no overfull boxes are expected for the current Zuum model.
  Inspect `documentation/latex/build/main.log` for details.

## CI and release behavior

The expected CI contract is simple:

1. Install Python 3.10+ with PyYAML and the LuaLaTeX/latexmk/biber toolchain.
2. Run `python scripts/build_docs.py` from the repository root.
3. Assert `documentation/latex/build/architecture.pdf` exists and is non-empty.

The repository workflows implement this contract:

- `.github/workflows/docs.yml` builds the PDF on pushes, pull requests and manual
  dispatch, checks the output and uploads it as the `architecture-pdf` artifact.
- `.github/workflows/release-assets.yml` builds the PDF for a release tag and
  attaches it to the GitHub release.

Generated fragments and build outputs are git-ignored; every CI run builds from
scratch from the committed sources. If your workflow installs only `PyYAML` and
`requirements-dev.txt`, no extra Python packages are needed for the document
build.

## Limitations and troubleshooting

- **Re-run behavior:** `latexmk` keeps auxiliary state in
  `documentation/latex/build/`. If a build looks stale, delete that directory or
  run `python scripts/build_docs.py --clean-generated` after removing `build/`.
- **Missing tools/packages:** the script names the missing executable(s) or
  `.sty` files. Install the TeX Live collections listed above. `--skip-compile`
  can be used to inspect generated LaTeX without a TeX installation.
- **LaTeX errors:** the script prints the last lines of the latexmk output and
  the first LaTeX errors from `build/main.log`; the full output is kept in
  `build/latexmk.log`.
- **Markdown subset:** complex Markdown in ADRs (tables, HTML, nested block
  quotes, reference-style links) is not interpreted; see the ADR section above.
- **Diagram layout:** the generated diagram uses a deterministic layered grid.
  Wide or very tall models are scaled to fit via `adjustbox`; for large models
  the diagram may become small on paper, so consult the generated `.tex` or the
  YAML model as well.
- **No verification results:** this pipeline renders the architecture model and
  ADRs only. Verification outcomes belong to verifier reports, not to this PDF.
- **Language support:** LuaLaTeX with Latin Modern covers Latin-script text
  (including Spanish). Other scripts require a suitable OpenType font and
  language configuration in `main.tex`.
- **PDF determinism:** content is deterministic; PDF timestamps and font
  subsetting can vary unless `SOURCE_DATE_EPOCH` is set and the TeX Live version
  is pinned.

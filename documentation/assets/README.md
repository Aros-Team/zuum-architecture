# Documentation assets

This directory is reserved for build products derived from the architecture
documentation (for example additional PDFs or exports). The primary generated
artifact is:

- `documentation/latex/build/architecture.pdf` — built from the YAML model by
  `scripts/build_docs.py`.

Build outputs under `documentation/latex/build/` and generated LaTeX fragments
under `documentation/latex/generated/` are git-ignored. Nothing in this
placeholder directory is required to build the PDF. See `docs/latex.md` for the
full pipeline documentation.

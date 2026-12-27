# LaTeX static assets

Optional static assets for the architecture document live here (for example a
product logo or a diagram image). No brand assets are shipped with the template;
the cover page and chapter styles are brand-neutral.

## Using an asset

Place the file in this directory and reference it from a static chapter or
`main.tex` relative to `documentation/latex/`, for example:

```latex
\includegraphics[width=0.4\linewidth]{assets/example-logo.png}
```

LuaLaTeX supports PDF, PNG and JPEG images directly. Prefer vector PDF or SVG
converted to PDF for diagrams. Keep asset filenames ASCII, lowercase and free of
spaces, and record the asset's license or origin in this README when you add one.

Model-derived diagrams belong in `generated/` (see `diagram-modules.tex`) or in
`diagrams/` if they are hand-authored; do not store generated output here.

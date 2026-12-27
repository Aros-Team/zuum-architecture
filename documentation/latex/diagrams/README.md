# Diagrams

The module diagram is generated from the YAML model into
`generated/diagram-modules.tex` by `scripts/build_docs.py`. Edit the model, not
the generated TikZ file.

Hand-authored TikZ diagrams can be placed in this directory as `.tex` files and
included from a chapter wrapper, for example:

```latex
\input{diagrams/context-overview.tex}
```

Recommended conventions for hand-authored diagrams:

- Wrap the `tikzpicture` in a `figure` environment with `\centering`, `\caption`
  and a stable `\label{fig:...}` so it appears in the list of figures and can be
  referenced with `\ref`.
- Use the document colours (`archnavy`, `archteal`, `archgray`, `archrule`) and
  standard TikZ libraries already loaded in `main.tex` (`arrows.meta`,
  `positioning`, `calc`, `backgrounds`).
- Wrap large pictures in `\begin{adjustbox}{max width=\linewidth}` so they do not
  overflow the text block.
- Do not copy model data (module names, rule IDs, interface paths) into a
  hand-authored diagram; keep model-derived diagrams generated so they cannot
  drift.

# Releases, Release Please and PDF assets

This repository uses Release Please to calculate versions from Conventional
Commits, and GitHub Actions to build the LaTeX PDF documentation and attach it
to published releases.

## Files

| File | Role |
| --- | --- |
| `release-please-config.json` | Release Please configuration: `release-type: simple`, package `zuum-architecture`, `bump-minor-pre-major: true`, `include-component-in-tag: false`, changelog path `CHANGELOG.md`. |
| `.release-please-manifest.json` | Current released version for the root package (`0.1.0`). |
| `version.txt` | Version file updated by the `simple` release type; starts at `0.1.0`. |
| `.github/workflows/release-please.yml` | Runs Release Please on pushes to `main` (and `workflow_dispatch`), and when a release is created builds/uploads the PDF assets in the same workflow run. |
| `.github/workflows/docs.yml` | Builds `documentation/latex/build/architecture.pdf` on pushes and pull requests and uploads it as an artifact. |
| `.github/workflows/release-assets.yml` | Manual recovery workflow (workflow_dispatch with a tag) to rebuild and re-upload PDF assets for an existing release. |

## How Release Please works here

1. Commits merged to `main` follow Conventional Commits:
   - `fix: ...` -> patch
   - `feat: ...` -> minor
   - `feat!: ...` or a `BREAKING CHANGE:` footer -> breaking
   - `docs:`, `chore:`, `ci:`, `refactor:`, `test:` -> no release on their own
2. The Release Please workflow opens or updates a pull request titled with the
   next version. The PR updates `CHANGELOG.md`, `version.txt` and
   `.release-please-manifest.json`.
3. Merging the release PR creates tag `vX.Y.Z` (because
   `include-component-in-tag` is `false`) and a GitHub Release with release
   notes.

With `bump-minor-pre-major: true`, while the version is `0.x` a breaking change
bumps the minor version instead of jumping to `1.0.0`. For example `0.1.0` plus
`feat!: ...` yields `0.2.0`. Once the repository reaches `1.0.0`, normal SemVer
applies. This repository's version is independent from the architecture format
`spec_version`; see `docs/versioning.md`.

## Required permissions and repository settings

Workflow permissions are declared explicitly in each workflow file:

| Workflow | Permissions | Why |
| --- | --- | --- |
| `release-please.yml` | `contents: write`, `pull-requests: write` | Create release PRs, tags and GitHub Releases. |
| `release-assets.yml` | top-level `contents: read`; job-level `contents: write` | Build from the tag and upload release assets with `gh release upload`. |
| `docs.yml` | `contents: read` | Build and upload a workflow artifact only. |
| `validate.yml` | `contents: read` | Read the repository and run validation/tests. |

Repository settings:

- **Settings -> Actions -> General -> Workflow permissions:** allow read and
  write permissions (or rely on the explicit workflow `permissions` blocks; the
  workflow blocks are sufficient for `GITHUB_TOKEN` when the repository policy
  allows them).
- **Allow GitHub Actions to create and approve pull requests** must be enabled
  when Release Please uses the default `GITHUB_TOKEN` to open release PRs.
- Branch protection on `main` must allow Release Please to open/update its PR
  (or use a token/app that can). Do not let the action push directly to a
  protected branch.

### Automatic PDF assets and token choice

`release-please.yml` publishes the PDF assets **in the same workflow run** that
creates the release:

1. the `release-please` job runs `googleapis/release-please-action@v4` and
   exposes `release_created` and `tag_name` as job outputs;
2. the `publish-pdf` job runs only when `release_created == 'true'`, checks out
   that tag, installs Python/PyYAML and LuaLaTeX, runs
   `python scripts/build_docs.py`, copies `architecture.pdf` and
   `architecture-<tag>.pdf`, and uploads both to the release with
   `gh release upload --clobber`;
3. it uses the built-in `GITHUB_TOKEN` with job-level `contents: write`, so it
   does not depend on the release event triggering another workflow.

`RELEASE_PLEASE_TOKEN` remains optional and is only needed for stricter branch
protection or organization policies; it is not required for PDF assets to be
attached.

`release-assets.yml` remains as a manual recovery workflow for existing releases:

```bash
gh workflow run release-assets.yml -f tag=v0.2.0
```

## PDF release assets

The `publish-pdf` job in `release-please.yml` (and the manual recovery
workflow `release-assets.yml`):

1. checks out the release tag (`needs.release-please.outputs.tag_name` or the
   manual `tag` input);
2. installs Python with `pyyaml` and the LuaLaTeX toolchain
   (`latexmk`, `texlive-luatex`, `texlive-latex-extra`,
   `texlive-lang-spanish`, `texlive-fonts-recommended`, `fonts-texgyre`);
3. runs `python scripts/build_docs.py`, which must produce
   `documentation/latex/build/architecture.pdf` (see `docs/latex.md`);
4. copies it to `architecture.pdf` and `architecture-<tag>.pdf` (for example
   `architecture-v0.2.0.pdf`);
5. uploads both to the GitHub Release with `gh release upload <tag> ... --clobber`
   using `GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}`.

`docs.yml` runs the same build on every push and pull request and uploads the
PDF as the `architecture-pdf` workflow artifact (not a release asset). For
local builds, install LuaLaTeX and run:

```bash
pip install pyyaml
python scripts/build_docs.py
ls documentation/latex/build/architecture.pdf
```

Build outputs (`documentation/latex/build/`, `documentation/latex/generated/`)
are git-ignored; PDFs are build artifacts attached to releases and workflow
runs, not committed files.

"""Tests for scripts/build_docs.py (fragment generation; LaTeX compile tested in CI)."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import build_docs  # noqa: E402


def _copy_docs_repo(tmp_path: Path) -> Path:
    """Copy the repository subset needed by build_docs.py --skip-compile."""
    target = tmp_path / "repo"
    target.mkdir()
    shutil.copy2(REPO_ROOT / "architecture.yaml", target / "architecture.yaml")
    for name in ("model", "decisions"):
        shutil.copytree(REPO_ROOT / name, target / name)
    shutil.copytree(
        REPO_ROOT / "documentation" / "latex",
        target / "documentation" / "latex",
        ignore=shutil.ignore_patterns("generated", "build"),
    )
    return target


def _run_build(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "build_docs.py"), "--root", str(root), "--skip-compile"],
        capture_output=True,
        text=True,
        check=False,
    )


def _edit_yaml(path: Path, mutator) -> None:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    mutator(data)
    path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")


def test_escape_helpers_cover_latex_specials():
    raw = r"a & b % c $ d # e _ f {g} ~ h ^ i \ j"
    escaped = build_docs.esc(raw)
    for token in (r"\&", r"\%", r"\$", r"\#", r"\_", r"\{", r"\}", r"\textasciitilde{}", r"\textasciicircum{}", r"\textbackslash{}"):
        assert token in escaped
    assert build_docs.esc("ventas") == "ventas"
    assert r"\allowbreak" in build_docs.esc_breakable("model/modules.yaml")


def test_markdown_inline_and_blocks():
    text = "Use **bold** and `code_with_underscore` with a [link](https://example.com/a_b)."
    rendered = build_docs.md_inline(text)
    assert r"\textbf{bold}" in rendered
    assert r"\texttt{code\_\allowbreak{}with\_\allowbreak{}underscore}" in rendered
    assert r"\href{\detokenize{https://example.com/a_b}}{link}" in rendered

    blocks = build_docs.md_to_latex("Intro paragraph.\n\n- first item\n- second item\n\n1. one\n2. two")
    assert "Intro paragraph." in blocks
    assert r"\begin{itemize}" in blocks and r"\item first item" in blocks
    assert r"\begin{enumerate}" in blocks and r"\item two" in blocks


def test_render_params_shapes():
    params = {
        "forbidden": [{"from": "ventas", "to": "api-cloud"}],
        "forbidden_resource_types": ["example_resource"],
        "decision": "ADR-0001",
    }
    rendered = build_docs.render_params(params)
    assert r"ventas $\rightarrow$ api-\allowbreak{}cloud" in rendered
    assert r"\textbf{forbidden\_\allowbreak{}resource\_\allowbreak{}types:}" in rendered
    assert r"example\_\allowbreak{}resource" in rendered
    assert build_docs.render_params(None) == ""


def test_generates_seeded_fragments_and_excludes_adr_template(tmp_path):
    root = _copy_docs_repo(tmp_path)
    result = _run_build(root)
    assert result.returncode == 0, result.stderr
    generated = root / "documentation" / "latex" / "generated"
    expected = {
        "metadata.tex",
        "model.tex",
        "system.tex",
        "modules.tex",
        "layers.tex",
        "interfaces.tex",
        "deployment.tex",
        "policies.tex",
        "identification.tex",
        "diagram-modules.tex",
        "adrs.tex",
    }
    assert expected <= {p.name for p in generated.glob("*.tex")}

    metadata = (generated / "metadata.tex").read_text(encoding="utf-8")
    assert r"\newcommand{\ArchSystemName}{Zuum}" in metadata
    assert r"\newcommand{\ArchSpecVersion}{1.0.0}" in metadata

    adrs = (generated / "adrs.tex").read_text(encoding="utf-8")
    assert "ADR-0001" in adrs
    assert "Stack del cliente local-first" in adrs
    assert r"\label{adr:ADR-0001-stack-cliente}" in adrs
    assert "ADR-0000" not in adrs
    assert r"ADR-\allowbreak{}template" in adrs  # mentioned only as excluded template
    assert r"\section{ADR-0000" not in adrs

    diagram = (generated / "diagram-modules.tex").read_text(encoding="utf-8")
    assert r"\label{fig:module-diagram}" in diagram
    assert r"\node[module]" in diagram
    assert r"\draw[relDependsOn]" in diagram


def test_special_characters_escape_and_empty_relations(tmp_path):
    root = _copy_docs_repo(tmp_path)

    def mutate_modules(data):
        data["relations"] = []
        data["modules"][0]["name"] = "Cat & Dog 50% $x_1$ #1 {a} ~ ^ \\"
        data["modules"][0]["description"] = "Line one\nline two with_underscore"
        data["modules"][0]["responsibilities"] = ["a & b", "c_d"]

    def mutate_system(data):
        data["name"] = "R&D 100% System"
        data["description"] = "Uses $ and _ and # safely"
        data["context"]["actors"][0]["name"] = "Operator & Co."

    def mutate_policies(data):
        data["rules"][0]["title"] = "No 100% $special_# chars"

    _edit_yaml(root / "model" / "modules.yaml", mutate_modules)
    _edit_yaml(root / "model" / "system.yaml", mutate_system)
    _edit_yaml(root / "model" / "policies.yaml", mutate_policies)

    result = _run_build(root)
    assert result.returncode == 0, result.stderr
    generated = root / "documentation" / "latex" / "generated"

    modules = (generated / "modules.tex").read_text(encoding="utf-8")
    assert r"Cat \& Dog 50\% \$x\_1\$ \#1 \{a\} \textasciitilde{} \textasciicircum{} \textbackslash{}" in modules
    assert r"\itshape No se declararon relaciones en el modelo." in modules

    system = (generated / "system.tex").read_text(encoding="utf-8")
    assert r"R\&D 100\% System" in system
    assert r"Operator \& Co." in system

    policies = (generated / "policies.tex").read_text(encoding="utf-8")
    assert r"No 100\% \$special\_\# chars" in policies

    diagram = (generated / "diagram-modules.tex").read_text(encoding="utf-8")
    assert r"Cat \& Dog 50\% \$x\_1\$ \#1 \{a\} \textasciitilde{} \textasciicircum{} \textbackslash{}" in diagram
    assert "No se declararon relaciones entre módulos en el modelo." in diagram
    assert r"\draw[relDependsOn]" not in diagram


def test_missing_model_file_fails_clearly(tmp_path):
    root = _copy_docs_repo(tmp_path)

    def mutate(arch):
        arch["model"]["modules"] = "model/does-not-exist.yaml"

    _edit_yaml(root / "architecture.yaml", mutate)
    result = _run_build(root)
    assert result.returncode == 1
    assert "references missing file 'model/does-not-exist.yaml'" in result.stderr


def test_missing_identification_is_graceful(tmp_path):
    root = _copy_docs_repo(tmp_path)

    def mutate(arch):
        del arch["model"]["identification"]

    _edit_yaml(root / "architecture.yaml", mutate)
    result = _run_build(root)
    assert result.returncode == 0, result.stderr
    identification = (root / "documentation" / "latex" / "generated" / "identification.tex").read_text(encoding="utf-8")
    assert r"\label{tab:identification-modules}" in identification
    assert r"\label{tab:identification-layers}" in identification
    assert "No se declararon convenciones de identificación de módulos" in identification


@pytest.mark.skipif(shutil.which("latexmk") is None, reason="LaTeX toolchain not installed")
def test_full_build_produces_pdf(tmp_path):
    root = _copy_docs_repo(tmp_path)
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "build_docs.py"), "--root", str(root)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    pdf = root / "documentation" / "latex" / "build" / "architecture.pdf"
    assert pdf.is_file()
    assert pdf.read_bytes().startswith(b"%PDF")
    assert pdf.stat().st_size > 20_000

"""Tests for scripts/validate_model.py."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path
from typing import Any, Callable

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_model  # noqa: E402


def _copy_repo(tmp_path: Path) -> Path:
    target = tmp_path / "repo"
    target.mkdir()
    shutil.copy2(REPO_ROOT / "architecture.yaml", target / "architecture.yaml")
    for name in ("model", "decisions"):
        shutil.copytree(REPO_ROOT / name, target / name)
    shutil.copytree(REPO_ROOT / "specification" / "schemas", target / "specification" / "schemas")
    return target


def _edit_yaml(path: Path, mutator: Callable[[Any], Any]) -> None:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    mutator(data)
    path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")


def _codes(result: validate_model.ValidationResult) -> list[str]:
    return [issue.code for issue in result.errors]


def _messages(result: validate_model.ValidationResult) -> str:
    return "\n".join(str(issue) for issue in result.errors)


def test_seeded_repository_is_valid():
    result = validate_model.validate_repository(REPO_ROOT)

    assert result.ok, _messages(result)
    assert "architecture.yaml" in result.checked_files
    assert "model/modules.yaml" in result.checked_files
    assert "model/identification.yaml" in result.checked_files


def test_cli_returns_zero_on_seeded_repository(capsys):
    exit_code = validate_model.main([str(REPO_ROOT)])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "validation passed" in captured.out.lower()
    assert captured.err == ""


def test_cli_returns_non_zero_on_invalid_repository(tmp_path, capsys):
    repo = _copy_repo(tmp_path)
    (repo / "model" / "policies.yaml").unlink()

    exit_code = validate_model.main([str(repo)])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "MISSING_FILE" in captured.err


@pytest.mark.parametrize(
    ("manifest_name", "expected"),
    [
        ("remove-name", "SCHEMA_VALIDATION_ERROR"),
        ("missing-model-key", "SCHEMA_VALIDATION_ERROR"),
        ("extra-property", "SCHEMA_VALIDATION_ERROR"),
    ],
)
def test_invalid_manifest_schema_fails(tmp_path, manifest_name, expected):
    repo = _copy_repo(tmp_path)
    manifest = repo / "architecture.yaml"

    if manifest_name == "remove-name":

        def mutate(data):
            del data["name"]
            return data

    elif manifest_name == "missing-model-key":

        def mutate(data):
            del data["model"]["policies"]
            return data

    else:

        def mutate(data):
            data["unexpected"] = True
            return data

    _edit_yaml(manifest, mutate)
    result = validate_model.validate_repository(repo)

    assert not result.ok
    assert expected in _codes(result)
    assert "architecture.yaml" in _messages(result)


@pytest.mark.parametrize(
    ("rel_path", "mutator", "expected_label"),
    [
        (
            "model/layers.yaml",
            lambda data: data["layers"][0].update({"order": "first"}),
            "model/layers.yaml",
        ),
        (
            "model/modules.yaml",
            lambda data: data.update({"schema_version": "2.0"}),
            "model/modules.yaml",
        ),
        (
            "model/policies.yaml",
            lambda data: data["rules"][0].update({"severity": "fatal"}),
            "model/policies.yaml",
        ),
        (
            "model/deployment.yaml",
            lambda data: data["environments"][0].pop("name"),
            "model/deployment.yaml",
        ),
        (
            "model/identification.yaml",
            lambda data: data.update({"unexpected": []}),
            "model/identification.yaml",
        ),
    ],
)
def test_invalid_model_schema_fails(tmp_path, rel_path, mutator, expected_label):
    repo = _copy_repo(tmp_path)
    _edit_yaml(repo / rel_path, mutator)

    result = validate_model.validate_repository(repo)

    assert not result.ok
    assert "SCHEMA_VALIDATION_ERROR" in _codes(result)
    assert expected_label in _messages(result)


@pytest.mark.parametrize("unsafe_path", ["../outside.yaml", "/etc/passwd"])
def test_unsafe_model_paths_are_rejected(tmp_path, unsafe_path):
    repo = _copy_repo(tmp_path)
    _edit_yaml(
        repo / "architecture.yaml",
        lambda data: data["model"].update({"system": unsafe_path}),
    )

    result = validate_model.validate_repository(repo)

    assert not result.ok
    assert "UNSAFE_PATH" in _codes(result)


def test_missing_model_file_fails(tmp_path):
    repo = _copy_repo(tmp_path)
    _edit_yaml(
        repo / "architecture.yaml",
        lambda data: data["model"].update({"modules": "model/missing.yaml"}),
    )

    result = validate_model.validate_repository(repo)

    assert "MISSING_FILE" in _codes(result)
    assert "model/missing.yaml" in _messages(result)


@pytest.mark.parametrize(
    ("rel_path", "mutator", "expected_snippet"),
    [
        (
            "model/modules.yaml",
            lambda d: d["modules"].append(
                {"id": "ventas", "name": "Duplicate", "layer": "dominio"}
            ),
            "duplicate id 'ventas'",
        ),
        (
            "model/layers.yaml",
            lambda d: d["layers"].append({"id": "dominio", "name": "Duplicate", "order": 4}),
            "duplicate id 'dominio'",
        ),
        (
            "model/policies.yaml",
            lambda d: d["rules"].append(
                {
                    "id": "ZUUM-ARCH-001",
                    "title": "Duplicate",
                    "severity": "info",
                    "verification": {"strategy": "test-annotation"},
                }
            ),
            "duplicate id 'ZUUM-ARCH-001'",
        ),
        (
            "model/system.yaml",
            lambda d: d["context"]["actors"].append({"id": "personal-local", "name": "Duplicate"}),
            "duplicate id 'personal-local'",
        ),
        (
            "model/system.yaml",
            lambda d: d["context"]["external_systems"].append(
                {"id": "factus", "name": "Duplicate"}
            ),
            "duplicate id 'factus'",
        ),
        (
            "model/interfaces.yaml",
            lambda d: d["interfaces"].append(
                {"id": "api-panel", "name": "Duplicate", "type": "other"}
            ),
            "duplicate id 'api-panel'",
        ),
        (
            "model/deployment.yaml",
            lambda d: d["environments"].append({"id": "produccion", "name": "Duplicate"}),
            "duplicate id 'produccion'",
        ),
        (
            "model/deployment.yaml",
            lambda d: d["components"].append({"id": "pos-local", "name": "Duplicate", "kind": "service"}),
            "duplicate id 'pos-local'",
        ),
    ],
)
def test_duplicate_ids_are_detected(tmp_path, rel_path, mutator, expected_snippet):
    repo = _copy_repo(tmp_path)
    _edit_yaml(repo / rel_path, mutator)

    result = validate_model.validate_repository(repo)

    assert "DUPLICATE_ID" in _codes(result)
    assert expected_snippet in _messages(result)


@pytest.mark.parametrize(
    ("rel_path", "mutator", "expected_snippet"),
    [
        (
            "model/modules.yaml",
            lambda d: d["modules"][0].update({"layer": "missing-layer"}),
            "unknown layer 'missing-layer'",
        ),
        (
            "model/modules.yaml",
            lambda d: d["relations"][0].update({"to": "missing-module"}),
            "relation to='missing-module'",
        ),
        (
            "model/interfaces.yaml",
            lambda d: d["interfaces"][0].update({"provider": "missing-module"}),
            "provider 'missing-module'",
        ),
        (
            "model/interfaces.yaml",
            lambda d: d["interfaces"][0].update({"consumers": ["missing-module"]}),
            "consumer 'missing-module'",
        ),
        (
            "model/deployment.yaml",
            lambda d: d["components"][0].update({"module": "missing-module"}),
            "unknown module 'missing-module'",
        ),
        (
            "model/identification.yaml",
            lambda d: d.setdefault("modules", {}).update({"ghost": {"paths": ["src/ghost/**"]}}),
            "mapping 'ghost'",
        ),
        (
            "model/identification.yaml",
            lambda d: d.setdefault("layers", {}).update({"ghost": {"paths": ["src/ghost/**"]}}),
            "mapping 'ghost'",
        ),
    ],
)
def test_unknown_references_are_detected(tmp_path, rel_path, mutator, expected_snippet):
    repo = _copy_repo(tmp_path)
    _edit_yaml(repo / rel_path, mutator)

    result = validate_model.validate_repository(repo)

    assert "UNKNOWN_REFERENCE" in _codes(result)
    assert expected_snippet in _messages(result)


@pytest.mark.parametrize(
    ("terraform_path", "expected"),
    [
        ("terraform/missing", "MISSING_FILE"),
        ("../terraform", "UNSAFE_PATH"),
        ("/tmp/terraform", "UNSAFE_PATH"),
    ],
)
def test_terraform_path_checks(tmp_path, terraform_path, expected):
    repo = _copy_repo(tmp_path)
    _edit_yaml(
        repo / "model" / "deployment.yaml",
        lambda d: d.update({"terraform": [{"path": terraform_path}]}),
    )

    result = validate_model.validate_repository(repo)

    assert expected in _codes(result)


def test_interface_source_must_exist(tmp_path):
    repo = _copy_repo(tmp_path)
    _edit_yaml(
        repo / "model" / "interfaces.yaml",
        lambda d: d["interfaces"][0].update({"source": "contracts/missing.yaml"}),
    )

    result = validate_model.validate_repository(repo)

    assert "MISSING_FILE" in _codes(result)
    assert "contracts/missing.yaml" in _messages(result)


def test_interface_source_must_be_relative(tmp_path):
    repo = _copy_repo(tmp_path)
    _edit_yaml(
        repo / "model" / "interfaces.yaml",
        lambda d: d["interfaces"][0].update({"source": "../secret.yaml"}),
    )

    result = validate_model.validate_repository(repo)

    assert "UNSAFE_PATH" in _codes(result)


def test_missing_adr_is_detected(tmp_path):
    repo = _copy_repo(tmp_path)

    def add_adr_rule(data):
        data["rules"].append(
            {
                "id": "ZUUM-ARCH-004",
                "title": "ADR recordado",
                "severity": "warning",
                "verification": {
                    "strategy": "adr",
                    "inspector": "adr",
                    "params": {"decision": "ADR-0001"},
                },
            }
        )
        return data

    _edit_yaml(repo / "model" / "policies.yaml", add_adr_rule)
    (repo / "decisions" / "ADR-0001-stack-cliente.md").unlink()

    result = validate_model.validate_repository(repo)

    assert "ADR_MISSING" in _codes(result)
    assert "ADR-0001" in _messages(result)


def test_adr_rule_requires_decision_param(tmp_path):
    repo = _copy_repo(tmp_path)

    def add_bad_adr_rule(data):
        data["rules"].append(
            {
                "id": "ZUUM-ARCH-004",
                "title": "ADR sin decision",
                "severity": "warning",
                "verification": {"strategy": "adr", "inspector": "adr", "params": {}},
            }
        )
        return data

    _edit_yaml(repo / "model" / "policies.yaml", add_bad_adr_rule)

    result = validate_model.validate_repository(repo)

    assert "MODEL_VALIDATION_ERROR" in _codes(result)
    assert "decision" in _messages(result)


def test_missing_decisions_directory_is_detected(tmp_path):
    repo = _copy_repo(tmp_path)
    shutil.rmtree(repo / "decisions")

    result = validate_model.validate_repository(repo)

    assert "MISSING_FILE" in _codes(result)
    assert "decisions" in _messages(result)


@pytest.mark.parametrize(
    ("spec_version", "valid"),
    [
        ("1.0.0", True),
        ("1.4.2", True),
        ("2.0.0", False),
        ("0.9.0", False),
        ("1.0", False),
        ("v1.0.0", False),
        ("1.0.0-beta.1", False),
    ],
)
def test_spec_version_enforcement(tmp_path, spec_version, valid):
    repo = _copy_repo(tmp_path)
    _edit_yaml(
        repo / "architecture.yaml",
        lambda data: data.update({"spec_version": spec_version}),
    )

    result = validate_model.validate_repository(repo)

    if valid:
        assert result.ok, _messages(result)
    else:
        assert not result.ok
        assert "UNSUPPORTED_SPEC_VERSION" in _codes(result)
        assert spec_version in _messages(result)


def test_validation_stops_before_model_checks_on_unsupported_spec_version(tmp_path):
    repo = _copy_repo(tmp_path)
    _edit_yaml(repo / "architecture.yaml", lambda data: data.update({"spec_version": "2.0.0"}))
    (repo / "model" / "modules.yaml").unlink()

    result = validate_model.validate_repository(repo)

    assert _codes(result) == ["UNSUPPORTED_SPEC_VERSION"]


def test_optional_identification_file_may_be_omitted(tmp_path):
    repo = _copy_repo(tmp_path)
    del_file = repo / "model" / "identification.yaml"
    del_file.unlink()
    _edit_yaml(
        repo / "architecture.yaml",
        lambda data: data["model"].pop("identification"),
    )

    result = validate_model.validate_repository(repo)

    assert result.ok, _messages(result)


def test_policy_parameter_semantics_are_validated(tmp_path):
    repo = _copy_repo(tmp_path)

    def mutate(policies):
        policies["rules"][0]["verification"]["params"]["forbidden"][0]["to"] = "ghost-module"
        policies["rules"][2]["verification"]["params"]["forbidden"][0]["from_layer"] = "ghost-layer"
        policies["rules"].append(
            {
                "id": "ZUUM-ARCH-004",
                "title": "Terraform vacio",
                "severity": "error",
                "verification": {
                    "strategy": "static-analysis",
                    "inspector": "terraform",
                    "params": {"forbidden_resource_types": []},
                },
            }
        )
        policies["rules"].append(
            {
                "id": "ZUUM-ARCH-005",
                "title": "ADR con estado invalido",
                "severity": "warning",
                "verification": {
                    "strategy": "adr",
                    "inspector": "adr",
                    "params": {"decision": "ADR-0001", "required_status": ""},
                },
            }
        )

    _edit_yaml(repo / "model" / "policies.yaml", mutate)
    result = validate_model.validate_repository(repo)

    messages = _messages(result)
    assert "MODEL_VALIDATION_ERROR" in _codes(result)
    assert "undefined module 'ghost-module'" in messages
    assert "undefined layer 'ghost-layer'" in messages
    assert "forbidden_resource_types must be a non-empty list of strings" in messages
    assert "required_status must be a non-empty string" in messages


def test_adr_heading_requires_colon_and_title(tmp_path):
    repo = _copy_repo(tmp_path)

    def add_adr_rule(data):
        data["rules"].append(
            {
                "id": "ZUUM-ARCH-004",
                "title": "ADR recordado",
                "severity": "warning",
                "verification": {
                    "strategy": "adr",
                    "inspector": "adr",
                    "params": {"decision": "ADR-0001"},
                },
            }
        )
        return data

    _edit_yaml(repo / "model" / "policies.yaml", add_adr_rule)
    adr = repo / "decisions" / "ADR-0001-stack-cliente.md"
    text = adr.read_text(encoding="utf-8").replace("# ADR-0001:", "# ADR-0001", 1)
    adr.write_text(text, encoding="utf-8")

    result = validate_model.validate_repository(repo)

    assert "ADR_MISSING" in _codes(result)

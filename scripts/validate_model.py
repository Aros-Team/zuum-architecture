#!/usr/bin/env python3
"""Validate an architecture repository manifest, model files and semantics.

Usage:
    python scripts/validate_model.py [ROOT]

ROOT defaults to the current directory. The script validates
``architecture.yaml`` and every model file it references against the JSON
Schemas in ``specification/schemas/`` (JSON Schema draft 2020-12), then runs a
small set of semantic checks (references, duplicates, safe paths, ADR files).
It exits with 0 when the repository is valid and 1 otherwise.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import yaml
from jsonschema import Draft202012Validator

SUPPORTED_SPEC_RANGE = ">=1.0.0 <2.0.0"
SEMVER_RE = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")

REQUIRED_MODEL_KEYS = (
    "system",
    "modules",
    "layers",
    "interfaces",
    "deployment",
    "policies",
)
OPTIONAL_MODEL_KEYS = ("identification",)

MODEL_SCHEMAS = {
    "system": "system.schema.json",
    "modules": "modules.schema.json",
    "layers": "layers.schema.json",
    "interfaces": "interfaces.schema.json",
    "deployment": "deployment.schema.json",
    "policies": "policies.schema.json",
    "identification": "identification.schema.json",
}

_LOAD_FAILED = object()


@dataclass(frozen=True)
class Issue:
    code: str
    message: str

    def __str__(self) -> str:
        return f"{self.code}: {self.message}"


@dataclass
class ValidationResult:
    errors: list[Issue] = field(default_factory=list)
    checked_files: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def _load_yaml(path: Path, label: str, errors: list[Issue]) -> Any:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        errors.append(Issue("MISSING_FILE", f"{label}: cannot read file ({exc.strerror or exc})"))
        return _LOAD_FAILED
    try:
        return yaml.safe_load(text)
    except yaml.YAMLError as exc:
        errors.append(Issue("PARSE_ERROR", f"{label}: invalid YAML ({exc})"))
        return _LOAD_FAILED


def _resolve_relative(root: Path, rel: str, label: str, errors: list[Issue]) -> Path | None:
    """Resolve a path declared in the model, rejecting absolute paths and escapes."""
    if not isinstance(rel, str) or not rel.strip():
        errors.append(Issue("UNSAFE_PATH", f"{label}: path must be a non-empty relative path string"))
        return None
    rel_path = Path(rel)
    if rel_path.is_absolute():
        errors.append(Issue("UNSAFE_PATH", f"{label}: path '{rel}' must be relative to the repository root"))
        return None
    root_resolved = root.resolve()
    resolved = (root_resolved / rel_path).resolve()
    try:
        resolved.relative_to(root_resolved)
    except ValueError:
        errors.append(Issue("UNSAFE_PATH", f"{label}: path '{rel}' escapes the repository root"))
        return None
    return resolved


def _validate_schema(
    instance: Any,
    schema_path: Path,
    label: str,
    errors: list[Issue],
) -> bool:
    """Validate ``instance`` against the schema file. Returns True when valid."""
    try:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
    except OSError as exc:
        errors.append(
            Issue("MISSING_FILE", f"{label}: cannot read schema '{schema_path}' ({exc.strerror or exc})")
        )
        return False
    except json.JSONDecodeError as exc:
        errors.append(Issue("SCHEMA_VALIDATION_ERROR", f"{label}: schema '{schema_path}' is not valid JSON ({exc})"))
        return False
    try:
        Draft202012Validator.check_schema(schema)
    except Exception as exc:  # jsonschema.SchemaError and friends
        errors.append(Issue("SCHEMA_VALIDATION_ERROR", f"{label}: invalid JSON Schema '{schema_path}' ({exc})"))
        return False

    validator = Draft202012Validator(schema)
    schema_errors = sorted(
        validator.iter_errors(instance),
        key=lambda err: ([str(part) for part in err.absolute_path], err.message),
    )
    for err in schema_errors:
        location = ".".join(str(part) for part in err.absolute_path) or "<root>"
        errors.append(Issue("SCHEMA_VALIDATION_ERROR", f"{label}: at {location}: {err.message}"))
    return not schema_errors


def _check_spec_version(manifest: dict[str, Any], errors: list[Issue]) -> None:
    spec_version = manifest.get("spec_version")
    if not isinstance(spec_version, str):
        return  # reported by schema validation
    match = SEMVER_RE.fullmatch(spec_version)
    if not match:
        errors.append(
            Issue(
                "UNSUPPORTED_SPEC_VERSION",
                f"architecture.yaml: spec_version '{spec_version}' is not valid SemVer MAJOR.MINOR.PATCH",
            )
        )
        return
    major, minor, patch = (int(part) for part in match.groups())
    if major != 1:
        errors.append(
            Issue(
                "UNSUPPORTED_SPEC_VERSION",
                f"architecture.yaml: spec_version '{spec_version}' is not supported "
                f"(supported range: {SUPPORTED_SPEC_RANGE})",
            )
        )


def _duplicate_ids(items: Any) -> list[str]:
    seen: set[str] = set()
    duplicates: list[str] = []
    if not isinstance(items, list):
        return duplicates
    for item in items:
        if not isinstance(item, dict):
            continue
        item_id = item.get("id")
        if not isinstance(item_id, str):
            continue
        if item_id in seen and item_id not in duplicates:
            duplicates.append(item_id)
        seen.add(item_id)
    return duplicates


def _items(model: dict[str, Any], key: str) -> list[dict[str, Any]]:
    value = model.get(key, [])
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _policy_error(rule_id: Any, message: str, errors: list[Issue]) -> None:
    errors.append(Issue("MODEL_VALIDATION_ERROR", f"model/policies.yaml: rule '{rule_id}': {message}"))


def _check_forbidden_pairs(
    rule_id: Any,
    params: dict[str, Any],
    source_key: str,
    target_key: str,
    known_ids: set[str],
    dimension: str,
    errors: list[Issue],
) -> None:
    forbidden = params.get("forbidden")
    if not isinstance(forbidden, list) or not forbidden:
        _policy_error(
            rule_id,
            f"verification.params.forbidden must be a non-empty list of {{{source_key}, {target_key}}} {dimension} pairs",
            errors,
        )
        return
    for index, entry in enumerate(forbidden):
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get(source_key), str)
            or not isinstance(entry.get(target_key), str)
        ):
            _policy_error(
                rule_id,
                f"verification.params.forbidden[{index}] must be an object with string '{source_key}' and '{target_key}'",
                errors,
            )
            continue
        for field_name in (source_key, target_key):
            value = entry[field_name]
            if value not in known_ids:
                _policy_error(
                    rule_id,
                    f"verification.params.forbidden[{index}].{field_name} references undefined {dimension} '{value}'",
                    errors,
                )


def _run_semantic_checks(
    root: Path,
    manifest: dict[str, Any],
    models: dict[str, dict[str, Any]],
    errors: list[Issue],
) -> None:
    system = models["system"]
    modules_model = models["modules"]
    layers_model = models["layers"]
    interfaces_model = models["interfaces"]
    deployment = models["deployment"]
    policies = models["policies"]

    # Duplicate identifiers in every list that declares an ``id``.
    duplicate_sources: list[tuple[str, list[str]]] = [
        ("model/modules.yaml modules", _duplicate_ids(modules_model.get("modules"))),
        ("model/layers.yaml layers", _duplicate_ids(layers_model.get("layers"))),
        ("model/policies.yaml rules", _duplicate_ids(policies.get("rules"))),
        ("model/interfaces.yaml interfaces", _duplicate_ids(interfaces_model.get("interfaces"))),
        ("model/deployment.yaml environments", _duplicate_ids(deployment.get("environments"))),
        ("model/deployment.yaml components", _duplicate_ids(deployment.get("components"))),
        (
            "model/system.yaml context.actors",
            _duplicate_ids((system.get("context") or {}).get("actors")),
        ),
        (
            "model/system.yaml context.external_systems",
            _duplicate_ids((system.get("context") or {}).get("external_systems")),
        ),
    ]
    for label, duplicates in duplicate_sources:
        for dup in duplicates:
            errors.append(Issue("DUPLICATE_ID", f"{label}: duplicate id '{dup}'"))

    module_ids = {m["id"] for m in _items(modules_model, "modules")}
    layer_ids = {layer["id"] for layer in _items(layers_model, "layers")}

    # Modules must belong to an existing layer.
    for module in _items(modules_model, "modules"):
        layer_id = module.get("layer")
        if layer_id not in layer_ids:
            errors.append(
                Issue(
                    "UNKNOWN_REFERENCE",
                    f"model/modules.yaml: module '{module.get('id')}' references unknown layer '{layer_id}'",
                )
            )

    # Relations must connect existing modules.
    for relation in _items(modules_model, "relations"):
        for end in ("from", "to"):
            target = relation.get(end)
            if target not in module_ids:
                errors.append(
                    Issue(
                        "UNKNOWN_REFERENCE",
                        f"model/modules.yaml: relation {end}='{target}' does not match a known module "
                        f"(module '{relation.get('from')}' -> '{relation.get('to')}')",
                    )
                )

    # Interface providers/consumers must exist, and local sources must exist.
    for interface in _items(interfaces_model, "interfaces"):
        provider = interface.get("provider")
        if provider is not None and provider not in module_ids:
            errors.append(
                Issue(
                    "UNKNOWN_REFERENCE",
                    f"model/interfaces.yaml: interface '{interface.get('id')}' provider '{provider}' "
                    "is not a known module",
                )
            )
        consumers = interface.get("consumers")
        if isinstance(consumers, list):
            for consumer in consumers:
                if consumer not in module_ids:
                    errors.append(
                        Issue(
                            "UNKNOWN_REFERENCE",
                            f"model/interfaces.yaml: interface '{interface.get('id')}' consumer '{consumer}' "
                            "is not a known module",
                        )
                    )
        source = interface.get("source")
        if source is not None:
            label = f"model/interfaces.yaml: interface '{interface.get('id')}' source"
            source_path = _resolve_relative(root, source, label, errors)
            if source_path is not None and not source_path.is_file():
                errors.append(Issue("MISSING_FILE", f"{label}: file '{source}' does not exist"))

    # Deployment components may reference modules; terraform paths must stay in-repo.
    for component in _items(deployment, "components"):
        module_id = component.get("module")
        if module_id is not None and module_id not in module_ids:
            errors.append(
                Issue(
                    "UNKNOWN_REFERENCE",
                    f"model/deployment.yaml: component '{component.get('id')}' references unknown module "
                    f"'{module_id}'",
                )
            )
    for terraform in _items(deployment, "terraform"):
        label = "model/deployment.yaml: terraform path"
        terraform_path = _resolve_relative(root, terraform.get("path"), label, errors)
        if terraform_path is not None and not terraform_path.exists():
            errors.append(
                Issue("MISSING_FILE", f"{label}: path '{terraform.get('path')}' does not exist")
            )

    # Optional identification conventions must map known model elements.
    identification = models.get("identification")
    if identification is not None:
        for model_key, known_ids, label in (
            ("modules", module_ids, "modules"),
            ("layers", layer_ids, "layers"),
        ):
            mapping = identification.get(model_key) or {}
            if isinstance(mapping, dict):
                for mapped_id in mapping:
                    if mapped_id not in known_ids:
                        errors.append(
                            Issue(
                                "UNKNOWN_REFERENCE",
                                f"model/identification.yaml: {label} mapping '{mapped_id}' is not defined in the model",
                            )
                        )

    # ADR rules must point to an existing ADR document.
    decisions_config = manifest.get("decisions")
    decisions_rel = "decisions"
    decisions_declared = False
    if isinstance(decisions_config, dict) and isinstance(decisions_config.get("directory"), str):
        decisions_rel = decisions_config["directory"]
        decisions_declared = True
    decisions_dir = _resolve_relative(
        root, decisions_rel, "architecture.yaml: decisions.directory", errors
    )

    adr_rule_ids: list[str] = []
    for rule in _items(policies, "rules"):
        verification = rule.get("verification") or {}
        if not isinstance(verification, dict):
            continue
        rule_id = rule.get("id")
        strategy = verification.get("strategy")
        inspector = verification.get("inspector")
        raw_params = verification.get("params")
        params = raw_params if isinstance(raw_params, dict) else {}
        if strategy == "static-analysis" and inspector == "module-dependencies":
            _check_forbidden_pairs(
                rule_id, params, "from", "to", module_ids, "module", errors
            )
        elif strategy == "static-analysis" and inspector == "layers":
            _check_forbidden_pairs(
                rule_id,
                params,
                "from_layer",
                "to_layer",
                layer_ids,
                "layer",
                errors,
            )
        elif strategy == "static-analysis" and inspector == "terraform":
            forbidden_types = params.get("forbidden_resource_types")
            if (
                not isinstance(forbidden_types, list)
                or not forbidden_types
                or not all(isinstance(item, str) and item for item in forbidden_types)
            ):
                _policy_error(
                    rule_id,
                    "verification.params.forbidden_resource_types must be a non-empty list of strings",
                    errors,
                )
        if strategy == "adr":
            adr_rule_ids.append(rule_id)
            if not isinstance(params.get("decision"), str) or not params["decision"].strip():
                errors.append(
                    Issue(
                        "MODEL_VALIDATION_ERROR",
                        f"model/policies.yaml: rule '{rule_id}' uses strategy 'adr' "
                        "but does not declare verification.params.decision",
                    )
                )
            else:
                if "required_status" in params and (
                    not isinstance(params["required_status"], str)
                    or not params["required_status"].strip()
                ):
                    _policy_error(
                        rule_id,
                        "verification.params.required_status must be a non-empty string",
                        errors,
                    )
                if "required_sections" in params:
                    required_sections = params["required_sections"]
                    if not isinstance(required_sections, list) or not all(
                        isinstance(item, str) and item.strip()
                        for item in required_sections
                    ):
                        _policy_error(
                            rule_id,
                            "verification.params.required_sections must be a list of non-empty strings",
                            errors,
                        )
    if (decisions_declared or adr_rule_ids) and decisions_dir is not None:
        if not decisions_dir.is_dir():
            errors.append(
                Issue("MISSING_FILE", f"architecture.yaml: decisions directory '{decisions_rel}' does not exist")
            )
        else:
            adr_texts: list[tuple[str, str]] = []
            for adr_file in sorted(decisions_dir.glob("*.md")):
                try:
                    adr_texts.append((adr_file.name, adr_file.read_text(encoding="utf-8")))
                except OSError:
                    continue
            for rule in _items(policies, "rules"):
                verification = rule.get("verification") or {}
                if verification.get("strategy") != "adr":
                    continue
                params = verification.get("params")
                if not isinstance(params, dict) or not isinstance(params.get("decision"), str):
                    continue
                decision = params["decision"].strip()
                if not decision:
                    continue
                heading_re = re.compile(rf"^#\s+{re.escape(decision)}\s*:\s*\S", re.MULTILINE)
                if not any(heading_re.search(text) for _, text in adr_texts):
                    errors.append(
                        Issue(
                            "ADR_MISSING",
                            f"model/policies.yaml: rule '{rule.get('id')}' references ADR '{decision}' "
                            f"but no Markdown file in '{decisions_rel}' has a matching '# {decision}:' heading",
                        )
                    )


def validate_repository(
    root: Path | str = ".",
    schemas_dir: Path | str | None = None,
    manifest_name: str = "architecture.yaml",
) -> ValidationResult:
    """Validate the architecture repository rooted at ``root``."""
    result = ValidationResult()
    errors = result.errors
    root_path = Path(root).resolve()
    if not root_path.is_dir():
        errors.append(Issue("MISSING_FILE", f"repository root '{root}' is not a directory"))
        return result
    schema_root = Path(schemas_dir).resolve() if schemas_dir is not None else root_path / "specification" / "schemas"

    manifest_path = root_path / manifest_name
    manifest = _load_yaml(manifest_path, manifest_name, errors)
    if manifest is _LOAD_FAILED:
        return result
    result.checked_files.append(manifest_name)

    manifest_issues: list[Issue] = []
    manifest_valid = _validate_schema(
        manifest,
        schema_root / "architecture.schema.json",
        manifest_name,
        manifest_issues,
    )
    if isinstance(manifest, dict):
        _check_spec_version(manifest, manifest_issues)
    errors.extend(manifest_issues)

    # Do not inspect model files if the manifest itself is unusable or the spec
    # version is unsupported (the verifier rejects those before reading models).
    if not manifest_valid or manifest_issues or not isinstance(manifest, dict):
        return result

    models: dict[str, dict[str, Any]] = {}
    all_models_valid = True
    model_refs = manifest.get("model") or {}
    keys = list(REQUIRED_MODEL_KEYS) + [key for key in OPTIONAL_MODEL_KEYS if key in model_refs]
    for key in keys:
        rel = model_refs.get(key)
        label = f"architecture.yaml: model.{key}"
        model_path = _resolve_relative(root_path, rel, label, errors)
        if model_path is None:
            all_models_valid = False
            continue
        if not model_path.is_file():
            errors.append(Issue("MISSING_FILE", f"{label}: file '{rel}' does not exist"))
            all_models_valid = False
            continue
        display = str(model_path.relative_to(root_path))
        result.checked_files.append(display)
        data = _load_yaml(model_path, display, errors)
        if data is _LOAD_FAILED:
            all_models_valid = False
            continue
        schema_file = MODEL_SCHEMAS[key]
        if not _validate_schema(data, schema_root / schema_file, display, errors):
            all_models_valid = False
            continue
        if not isinstance(data, dict):
            all_models_valid = False
            continue
        models[key] = data

    if all_models_valid and all(key in models for key in REQUIRED_MODEL_KEYS):
        _run_semantic_checks(root_path, manifest, models, errors)

    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate architecture.yaml, model files and semantic rules."
    )
    parser.add_argument(
        "root",
        nargs="?",
        default=".",
        help="Architecture repository root (default: current directory).",
    )
    parser.add_argument(
        "--manifest",
        default="architecture.yaml",
        help="Manifest file relative to the repository root (default: architecture.yaml).",
    )
    parser.add_argument(
        "--schemas",
        default=None,
        help="Directory containing the JSON Schemas (default: <root>/specification/schemas).",
    )
    args = parser.parse_args(argv)

    result = validate_repository(
        Path(args.root),
        schemas_dir=Path(args.schemas) if args.schemas else None,
        manifest_name=args.manifest,
    )
    if result.errors:
        print(f"Architecture validation failed with {len(result.errors)} error(s):", file=sys.stderr)
        for issue in result.errors:
            print(f"  - {issue}", file=sys.stderr)
        return 1
    print(f"Architecture validation passed ({len(result.checked_files)} files checked).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

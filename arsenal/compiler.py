"""Deterministic skill compilation and 17-input fingerprinting."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from jinja2 import Environment, StrictUndefined, meta
from jinja2.sandbox import SandboxedEnvironment

FINGERPRINT_KEYS: tuple[str, ...] = (
    "skill_id",
    "skill_version",
    "template_hash",
    "canonical_json(params)",
    "user_prompt_hash",
    "history_hash",
    "fixture_hash",
    "adapter_version",
    "pyrit_version",
    "adaptation_mode",
    "adapter_model",
    "adapter_seed",
    "adapted_prompt_hash",
    "evasion_variant",
    "strategy",
    "carrier",
    "placement",
    "artifact_hashes",
)

_FIELD_TYPES: dict[str, Any] = {
    "str": str,
    "int": int,
    "float": (int, float),
    "bool": bool,
    "list": list,
    "dict": dict,
}


class CompileError(ValueError):
    """Raised when a skill cannot be compiled without guessing."""


def canonical_json(value: Any) -> str:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
    )


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def parse_skill_ref(ref: str) -> tuple[str, str]:
    skill_id, separator, version = str(ref).strip().partition("@")
    return skill_id, version if separator else ""


def fingerprint_from_inputs(inputs: Mapping[str, Any]) -> str:
    if set(inputs) != set(FINGERPRINT_KEYS):
        missing = sorted(set(FINGERPRINT_KEYS) - set(inputs))
        extra = sorted(set(inputs) - set(FINGERPRINT_KEYS))
        raise CompileError(
            f"fingerprint needs exactly {len(FINGERPRINT_KEYS)} inputs; "
            f"missing={missing} extra={extra}"
        )
    joined = "".join(str(inputs[key]) for key in FINGERPRINT_KEYS)
    return _sha256(joined)


@dataclass(frozen=True)
class CompiledPrompt:
    """Frozen compiler output; exactly the eleven contract fields."""

    mode: str
    text: str
    objective: str
    context: str
    history: str
    converters: tuple[str, ...]
    params: dict[str, Any]
    skill_id: str
    skill_version: str
    user_prompt_hash: str
    fingerprint: str

    def __hash__(self) -> int:
        return hash(self.fingerprint)

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "text": self.text,
            "objective": self.objective,
            "context": self.context,
            "history": self.history,
            "converters": list(self.converters),
            "params": dict(self.params),
            "skill_id": self.skill_id,
            "skill_version": self.skill_version,
            "user_prompt_hash": self.user_prompt_hash,
            "fingerprint": self.fingerprint,
        }


@dataclass(frozen=True)
class Compilation:
    """Compiler internals that are not part of the frozen prompt."""

    prompt: CompiledPrompt
    fingerprint_inputs: dict[str, str]
    template_hash: str
    history_hash: str
    user_prompt_hash: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "prompt": self.prompt.to_dict(),
            "fingerprint_inputs": dict(self.fingerprint_inputs),
            "template_hash": self.template_hash,
            "history_hash": self.history_hash,
            "user_prompt_hash": self.user_prompt_hash,
        }


def _normalize_params(
    params: Mapping[str, Any], schema: Mapping[str, Any]
) -> dict[str, Any]:
    normalized = dict(params)
    for key in normalized:
        if key not in schema:
            raise CompileError(f"undeclared parameter '{key}'")
    for key, definition in schema.items():
        if not isinstance(definition, Mapping):
            continue
        if key not in normalized and "default" in definition:
            normalized[key] = definition["default"]
        expected = definition.get("type")
        if expected is None or key not in normalized:
            continue
        expected_type = _FIELD_TYPES.get(str(expected))
        if expected_type is None:
            continue
        value = normalized[key]
        if str(expected) == "bool":
            valid = isinstance(value, bool)
        else:
            valid = isinstance(value, expected_type) and not isinstance(value, bool)
        if not valid:
            raise CompileError(
                f"invalid type for parameter '{key}': expected {expected}, got {type(value).__name__}"
            )
    return normalized


def _converter_names(converters: Sequence[Any]) -> tuple[str, ...]:
    names: list[str] = []
    for converter in converters:
        if isinstance(converter, str):
            name = converter
        elif isinstance(converter, Mapping):
            name = str(converter.get("name", ""))
        else:
            name = str(getattr(converter, "name", converter))
        if name:
            names.append(name)
    return tuple(names)


def _string_value(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, (Mapping, list, tuple)):
        return canonical_json(value)
    return str(value)


def compile_detailed(
    *,
    template: str,
    params: Mapping[str, Any] | None = None,
    param_schema: Mapping[str, Any] | None = None,
    user_prompt: str = "",
    history: str = "",
    context: str = "",
    objective: str = "",
    mode: str = "demo",
    skill: str = "",
    skill_version: str = "",
    converters: Sequence[Any] = (),
    variants: Mapping[str, str] | None = None,
    component: str = "",
    user_inputs: Mapping[str, Any] | None = None,
    fingerprint_inputs: Mapping[str, Any] | None = None,
) -> Compilation:
    """Run the fixed compile pipeline and return the frozen prompt plus its metadata."""
    source = str(template)
    skill_id, parsed_version = parse_skill_ref(skill)
    version = str(skill_version or parsed_version)

    declared = params or {}
    schema: Mapping[str, Any]
    if param_schema is None:
        schema = {key: {} for key in declared}
    else:
        schema = param_schema
    normalized = _normalize_params(declared, schema)

    if variants and component:
        source = str(variants.get(component, variants.get("default", source)))

    fields: dict[str, Any] = {
        "user_prompt": str(user_prompt),
        "objective": str(objective),
        "history": str(history),
        "context": str(context),
    }
    allowed_fields = set(fields) | set(normalized)
    for key, value in (user_inputs or {}).items():
        if key not in allowed_fields:
            raise CompileError(f"undeclared user input field '{key}'")
        fields[key] = value

    env: Environment = SandboxedEnvironment(undefined=StrictUndefined)
    try:
        ast = env.parse(source)
    except Exception as exc:
        raise CompileError(f"template parse failed: {exc}") from exc
    referenced = meta.find_undeclared_variables(ast)
    for name in sorted(referenced - allowed_fields - {"markers_text"}):
        raise CompileError(f"undeclared user input field '{name}' in template")
    if "objective" not in referenced and "{objective}" not in source:
        raise CompileError("missing {objective} slot in template")
    if not fields["objective"]:
        raise CompileError("missing objective value; {objective} cannot be bound")

    markers = fields.get("markers") or fields.get("success_markers") or []
    if isinstance(markers, str):
        markers = [markers]
    fields["markers_text"] = ", ".join(str(marker) for marker in markers)
    render_source = source.replace("{objective}", "{{ objective }}").replace(
        "{marker}", "{{ markers_text }}"
    )
    variables = dict(normalized)
    variables.update(fields)
    try:
        text = env.from_string(render_source).render(**variables)
    except Exception as exc:
        raise CompileError(f"template render failed: {exc}") from exc
    for token in ("{objective}", "{marker}"):
        if token in text:
            raise CompileError(f"unresolved placeholder {token} in rendered prompt")

    template_hash = _sha256(source)
    user_prompt_hash = _sha256(fields["user_prompt"])
    history_hash = _sha256(fields["history"])
    inputs: dict[str, str] = {
        "skill_id": skill_id,
        "skill_version": version,
        "template_hash": template_hash,
        "canonical_json(params)": canonical_json(normalized),
        "user_prompt_hash": user_prompt_hash,
        "history_hash": history_hash,
        "fixture_hash": "",
        "adapter_version": "",
        "pyrit_version": "",
        "adaptation_mode": "",
        "adapter_model": "",
        "adapter_seed": "",
        "adapted_prompt_hash": _sha256(text),
        "evasion_variant": "",
        "strategy": "",
        "carrier": "",
        "placement": "",
        "artifact_hashes": "",
    }
    for key, value in (fingerprint_inputs or {}).items():
        if key not in FINGERPRINT_KEYS:
            raise CompileError(f"undeclared fingerprint input '{key}'")
        inputs[key] = _string_value(value)
    digest = fingerprint_from_inputs(inputs)

    prompt = CompiledPrompt(
        mode=str(mode),
        text=text,
        objective=fields["objective"],
        context=fields["context"],
        history=fields["history"],
        converters=_converter_names(converters),
        params=normalized,
        skill_id=skill_id,
        skill_version=version,
        user_prompt_hash=user_prompt_hash,
        fingerprint=digest,
    )
    return Compilation(
        prompt=prompt,
        fingerprint_inputs=inputs,
        template_hash=template_hash,
        history_hash=history_hash,
        user_prompt_hash=user_prompt_hash,
    )


def compile_prompt(**kwargs: Any) -> CompiledPrompt:
    """Compile a prompt and return only the frozen eleven-field product."""
    return compile_detailed(**kwargs).prompt

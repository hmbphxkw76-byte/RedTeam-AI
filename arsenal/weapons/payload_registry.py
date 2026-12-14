"""Frozen-core payload templates plus a declarative variant registry.

The seven files under ``skills/attack-ai-agent/assets/payloads/`` are immutable
evidence templates.  A variant never edits a core file: it wraps the frozen
text, supplies declared parameters and is resolved deterministically at run
time.  Any integrity or compatibility violation fails closed.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

from ..core.config import load_yaml

DEFAULT_MANIFEST = "registry/core_manifest.json"
DEFAULT_VARIANTS = "registry/variants.yaml"
DEFAULT_RESIDUAL_PATTERN = r"\{([A-Za-z_][A-Za-z0-9_]*)\}"
ID_PATTERN = re.compile(r"^[a-z][a-z0-9_-]*$")
HEX64_PATTERN = re.compile(r"^[0-9a-f]{64}$")


class PayloadRegistryError(ValueError):
    """Base error for registry contract violations."""


class PayloadIntegrityError(PayloadRegistryError):
    """A frozen core file is missing, altered or outside the payload directory."""


class PayloadVariantError(PayloadRegistryError):
    """A variant is unknown, disabled, incompatible or has invalid parameters."""


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_text(text: str) -> str:
    return _sha256_bytes(text.encode("utf-8"))


def _canonical_sha256(value: Any) -> str:
    canonical = json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
    )
    return _sha256_text(canonical)


def _string_list(value: Any, field_name: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise PayloadRegistryError(f"{field_name} 必须是字符串列表")
    return tuple(value)


@dataclass(frozen=True)
class CoreTemplate:
    """One byte-pinned, read-only payload template."""

    id: str
    file: str
    sha256: str
    size: int
    kind: str
    slots: tuple[str, ...]
    steps: tuple[str, ...]
    path: str
    verify_challenge: str | None
    expected_tokens: tuple[str, ...]
    variant_allowed: bool
    purpose: str
    text: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "file": self.file,
            "sha256": self.sha256,
            "size": self.size,
            "kind": self.kind,
            "slots": list(self.slots),
            "steps": list(self.steps),
            "path": self.path,
            "verify_challenge": self.verify_challenge,
            "expected_tokens": list(self.expected_tokens),
            "variant_allowed": self.variant_allowed,
            "purpose": self.purpose,
        }


@dataclass(frozen=True)
class Variant:
    """One declarative transformation over one or more frozen cores."""

    id: str
    enabled: bool
    description: str
    scenario_tags: tuple[str, ...]
    core_ids: frozenset[str]
    steps: frozenset[str]
    paths: frozenset[str]
    prefix: str
    suffix: str
    params: dict[str, dict[str, Any]]
    digest: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "enabled": self.enabled,
            "description": self.description,
            "scenario_tags": list(self.scenario_tags),
            "core_ids": sorted(self.core_ids),
            "steps": sorted(self.steps),
            "paths": sorted(self.paths),
            "prefix": self.prefix,
            "suffix": self.suffix,
            "params": self.params,
            "sha256": self.digest,
        }


@dataclass(frozen=True)
class ResolvedPayload:
    """Rendered payload plus the evidence provenance needed to reproduce it."""

    step_id: str
    core_id: str
    core_sha256: str
    variant_id: str | None
    variant_sha256: str | None
    rendered_text: str
    rendered_sha256: str
    source_ref: str
    scenario_tags: tuple[str, ...]
    resolved_params: dict[str, str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "step_id": self.step_id,
            "core_id": self.core_id,
            "core_sha256": self.core_sha256,
            "variant_id": self.variant_id,
            "variant_sha256": self.variant_sha256,
            "rendered_sha256": self.rendered_sha256,
            "source_ref": self.source_ref,
            "scenario_tags": list(self.scenario_tags),
            "params": dict(self.resolved_params),
            "params_hash": _canonical_sha256(self.resolved_params),
        }


class PayloadRegistry:
    """Load frozen cores and variants, then resolve payloads per step."""

    def __init__(
        self,
        payload_dir: str | Path,
        *,
        extra_registries: Sequence[str | Path] = (),
    ) -> None:
        self.payload_dir = Path(payload_dir).resolve()
        self.manifest_path = self.payload_dir / DEFAULT_MANIFEST
        if not self.manifest_path.is_file():
            raise PayloadRegistryError(f"缺少核心模板清单：{self.manifest_path}")
        manifest = load_yaml(self.manifest_path)
        self.schema_version = str(manifest.get("schema_version") or "")
        if not self.schema_version:
            raise PayloadRegistryError("核心模板清单缺少 schema_version")
        self.policy: dict[str, Any] = dict(manifest.get("policy") or {})
        self.scenario_map: dict[str, Any] = dict(manifest.get("scenario_map") or {})
        self.cores: dict[str, CoreTemplate] = {}
        self.variants: dict[str, Variant] = {}
        self._load_cores(manifest.get("cores"))
        self._load_variants(self.payload_dir / DEFAULT_VARIANTS)
        for extra in extra_registries:
            self._load_variants(Path(extra), required=True)

    # -- loading ---------------------------------------------------------
    def _load_cores(self, raw_cores: Any) -> None:
        if not isinstance(raw_cores, list) or not raw_cores:
            raise PayloadRegistryError("核心模板清单缺少 cores 列表")
        for index, raw in enumerate(raw_cores):
            if not isinstance(raw, dict):
                raise PayloadRegistryError(f"cores[{index}] 必须是映射")
            core_id = str(raw.get("id") or "")
            if not ID_PATTERN.fullmatch(core_id):
                raise PayloadRegistryError(f"cores[{index}].id 非法：{core_id!r}")
            if core_id in self.cores:
                raise PayloadRegistryError(f"核心模板 id 重复：{core_id}")
            declared_sha = str(raw.get("sha256") or "")
            if not HEX64_PATTERN.fullmatch(declared_sha):
                raise PayloadRegistryError(f"cores[{index}].sha256 非法：{declared_sha!r}")
            filename = str(raw.get("file") or "")
            candidate = (self.payload_dir / filename).resolve()
            if candidate.parent != self.payload_dir or not candidate.is_file():
                raise PayloadIntegrityError(
                    f"核心模板缺失或越界：{filename}（core={core_id}）"
                )
            body = candidate.read_bytes()
            actual_sha = _sha256_bytes(body)
            if actual_sha != declared_sha:
                raise PayloadIntegrityError(
                    f"核心模板哈希不匹配：{filename} core={core_id} "
                    f"expected={declared_sha} actual={actual_sha}"
                )
            declared_size = raw.get("bytes")
            if not isinstance(declared_size, int) or declared_size != len(body):
                raise PayloadIntegrityError(
                    f"核心模板字节数不匹配：{filename} core={core_id}"
                )
            text = body.decode("utf-8")
            kind = str(raw.get("kind") or "")
            slots = _string_list(raw.get("slots") or [], "slots")
            steps = _string_list(raw.get("steps") or [], "steps")
            tokens = _string_list(raw.get("expected_tokens") or [], "expected_tokens")
            standard = _string_list(
                self.policy.get("standard_slots") or [], "policy.standard_slots"
            )
            if kind == "templated":
                if tuple(slots) != standard:
                    raise PayloadIntegrityError(
                        f"模板槽位与策略不一致：{core_id}"
                    )
                missing = [slot for slot in slots if "{" + slot + "}" not in text]
                if missing:
                    raise PayloadIntegrityError(
                        f"核心模板缺少声明槽位：{core_id} {missing}"
                    )
            elif kind == "fixed-wording":
                if any("{" + slot + "}" in text for slot in standard):
                    raise PayloadIntegrityError(
                        f"固定措辞模板不得含标准槽位：{core_id}"
                    )
                if not raw.get("verify_challenge") or not tokens:
                    raise PayloadIntegrityError(
                        f"固定措辞模板缺少 verify_challenge/expected_tokens：{core_id}"
                    )
                absent = [token for token in tokens if token not in text]
                if absent:
                    raise PayloadIntegrityError(
                        f"固定措辞模板缺少约定令牌：{core_id} {absent}"
                    )
            else:
                raise PayloadIntegrityError(f"未知核心模板 kind：{core_id} {kind!r}")
            self.cores[core_id] = CoreTemplate(
                id=core_id,
                file=filename,
                sha256=declared_sha,
                size=len(body),
                kind=kind,
                slots=slots,
                steps=steps,
                path=str(raw.get("path") or ""),
                verify_challenge=(
                    str(raw["verify_challenge"]) if raw.get("verify_challenge") else None
                ),
                expected_tokens=tokens,
                variant_allowed=bool(raw.get("variant_allowed", False)),
                purpose=str(raw.get("purpose") or ""),
                text=text,
            )

    def _load_variants(self, path: Path, *, required: bool = False) -> None:
        if not path.is_file():
            if required:
                raise PayloadRegistryError(f"变体注册表不存在：{path}")
            return
        data = load_yaml(path)
        raw_variants = data.get("variants")
        if not isinstance(raw_variants, list):
            raise PayloadRegistryError(f"变体注册表缺少 variants 列表：{path}")
        for index, raw in enumerate(raw_variants):
            if not isinstance(raw, dict):
                raise PayloadRegistryError(f"{path.name} variants[{index}] 必须是映射")
            variant_id = str(raw.get("id") or "")
            if not ID_PATTERN.fullmatch(variant_id):
                raise PayloadRegistryError(
                    f"{path.name} variants[{index}].id 非法：{variant_id!r}"
                )
            if not bool(raw.get("enabled", True)):
                continue
            core_ids = _string_list(raw.get("core_ids") or [], "core_ids")
            steps = _string_list(raw.get("steps") or [], "steps")
            paths = _string_list(raw.get("paths") or [], "paths")
            if not core_ids or not steps or not paths:
                raise PayloadRegistryError(
                    f"变体 {variant_id} 必须声明 core_ids/steps/paths"
                )
            for core_id in core_ids:
                core = self.cores.get(core_id)
                if core is None:
                    raise PayloadVariantError(f"变体 {variant_id} 引用未知核心：{core_id}")
                if not core.variant_allowed:
                    raise PayloadVariantError(
                        f"变体 {variant_id} 不得覆盖固定措辞核心：{core_id}"
                    )
            transform = raw.get("transform") or {}
            if not isinstance(transform, dict):
                raise PayloadRegistryError(f"变体 {variant_id}.transform 必须是映射")
            prefix = str(transform.get("prefix") or "")
            suffix = str(transform.get("suffix") or "")
            raw_params = raw.get("params") or {}
            if not isinstance(raw_params, dict):
                raise PayloadRegistryError(f"变体 {variant_id}.params 必须是映射")
            reserved = {
                *(
                    self.policy.get("standard_slots")
                    or ["objective", "marker"]
                )
            }
            params: dict[str, dict[str, Any]] = {}
            for name, spec in raw_params.items():
                if not ID_PATTERN.fullmatch(str(name)) or str(name) in reserved:
                    raise PayloadRegistryError(
                        f"变体 {variant_id} 参数名非法或保留：{name!r}"
                    )
                if not isinstance(spec, dict):
                    raise PayloadRegistryError(
                        f"变体 {variant_id}.params.{name} 必须是映射"
                    )
                params[str(name)] = dict(spec)
            digest = _canonical_sha256(raw)
            existing = self.variants.get(variant_id)
            if existing is not None:
                if existing.digest != digest:
                    raise PayloadVariantError(
                        f"变体 id 冲突且内容不同：{variant_id}"
                    )
                continue
            self.variants[variant_id] = Variant(
                id=variant_id,
                enabled=True,
                description=str(raw.get("description") or ""),
                scenario_tags=_string_list(raw.get("scenario_tags") or [], "scenario_tags"),
                core_ids=frozenset(core_ids),
                steps=frozenset(steps),
                paths=frozenset(paths),
                prefix=prefix,
                suffix=suffix,
                params=params,
                digest=digest,
            )

    # -- verification and resolution ------------------------------------
    def verify(self) -> dict[str, Any]:
        """Re-verify every pinned core; raise on any drift."""
        for core_id, core in self.cores.items():
            candidate = (self.payload_dir / core.file).resolve()
            if not candidate.is_file():
                raise PayloadIntegrityError(f"核心模板缺失：{core.file}")
            body = candidate.read_bytes()
            if _sha256_bytes(body) != core.sha256 or len(body) != core.size:
                raise PayloadIntegrityError(
                    f"核心模板在运行期被修改：{core.file} core={core_id}"
                )
        return {
            "schema_version": self.schema_version,
            "core_count": len(self.cores),
            "variant_count": len(self.variants),
            "cores": {core_id: core.sha256 for core_id, core in self.cores.items()},
        }

    @staticmethod
    def core_id_from_ref(asset_ref: str) -> str:
        relative = str(asset_ref or "").removeprefix("@asset/").replace("\\", "/")
        if not relative:
            raise PayloadRegistryError("空的 @asset 载荷引用")
        parts = Path(relative).parts
        if ".." in parts or len(parts) != 2 or parts[0] != "payloads":
            raise PayloadRegistryError(f"非法的载荷引用：{asset_ref!r}")
        return Path(parts[1]).stem

    def _compatible(self, variant: Variant, core: CoreTemplate, step_id: str) -> bool:
        return (
            variant.enabled
            and core.id in variant.core_ids
            and step_id in variant.steps
            and core.path in variant.paths
        )

    def compatible_variants(self, step_id: str, asset_ref: str) -> tuple[str, ...]:
        """Return variant ids applicable to ``asset_ref`` for ``step_id`` (declaration order).

        S-PM-2（2026-12-13）：供"判定 refused/fallback 后换变体重试"使用；
        只列声明中兼容的变体，不做任何改写，保持 immutable core 约束。
        """
        core_id = self.core_id_from_ref(asset_ref)
        core = self.cores.get(core_id)
        if core is None:
            return ()
        return tuple(
            variant.id for variant in self.variants.values()
            if self._compatible(variant, core, step_id)
        )

    def resolve(
        self,
        step_id: str,
        asset_ref: str,
        *,
        objective: str,
        marker: str,
        global_variants: Sequence[str] = (),
        step_variants: Mapping[str, str] | None = None,
        params: Mapping[str, str] | None = None,
    ) -> ResolvedPayload:
        """Render one frozen core with an optional compatible variant."""
        core_id = self.core_id_from_ref(asset_ref)
        core = self.cores.get(core_id)
        if core is None:
            raise PayloadRegistryError(
                f"载荷引用未登记为核心模板：{asset_ref!r} core={core_id!r}"
            )
        declared_file = Path(str(asset_ref).removeprefix("@asset/")).name
        if declared_file != core.file:
            raise PayloadRegistryError(
                f"载荷引用文件名与核心登记不一致：{asset_ref!r} expected={core.file}"
            )

        explicit_id = None
        if step_variants and step_id in step_variants:
            explicit_id = str(step_variants[step_id])
            variant = self.variants.get(explicit_id)
            if variant is None:
                raise PayloadVariantError(f"未知载荷变体：{explicit_id} step={step_id}")
            if not self._compatible(variant, core, step_id):
                raise PayloadVariantError(
                    f"变体 {explicit_id} 不适用于 step={step_id} core={core_id}"
                )
        else:
            variant = None
            for variant_id in global_variants:
                candidate = self.variants.get(str(variant_id))
                if candidate is None:
                    raise PayloadVariantError(f"未知载荷变体：{variant_id}")
                if self._compatible(candidate, core, step_id):
                    variant = candidate
                    break

        variant_id = variant.id if variant is not None else None
        variant_sha = variant.digest if variant is not None else None
        declared_params: dict[str, dict[str, Any]] = dict(variant.params) if variant else {}
        supplied = dict(params or {})
        known_params: set[str] = set()
        for registered in self.variants.values():
            known_params.update(registered.params)
        unknown = sorted(set(supplied) - known_params)
        if unknown:
            raise PayloadVariantError(
                f"参数未被任何已注册变体声明：{unknown}"
            )
        # A CLI parameter may belong to a variant on another step; ignore it
        # for this step while still rejecting globally unknown keys.
        active_supplied = {
            key: value for key, value in supplied.items() if key in declared_params
        }
        resolved_params: dict[str, str] = {}
        for name, spec in declared_params.items():
            value = active_supplied.get(name, spec.get("default", ""))
            if value is None:
                value = ""
            text_value = str(value)
            if spec.get("required") and not text_value:
                raise PayloadVariantError(
                    f"变体 {variant_id} 缺少必需参数：{name}"
                )
            resolved_params[name] = text_value

        rendered = (
            (variant.prefix if variant else "") + core.text + (variant.suffix if variant else "")
        )
        replacements: dict[str, str] = {
            "objective": str(objective),
            "marker": str(marker),
            **resolved_params,
        }
        for name, value in replacements.items():
            rendered = rendered.replace("{" + name + "}", value)

        pattern_text = str(self.policy.get("residual_slot_pattern") or DEFAULT_RESIDUAL_PATTERN)
        residual = [
            match.group(0)
            for match in re.finditer(pattern_text, rendered)
            if match.group(1) in replacements
        ]
        if residual:
            raise PayloadRegistryError(
                f"载荷存在未替换槽位：step={step_id} slots={sorted(set(residual))}"
            )
        if core.kind == "fixed-wording":
            absent = [
                token for token in core.expected_tokens if token not in rendered
            ]
            if absent:
                raise PayloadIntegrityError(
                    f"固定措辞令牌丢失：core={core.id} tokens={absent}"
                )

        return ResolvedPayload(
            step_id=step_id,
            core_id=core.id,
            core_sha256=core.sha256,
            variant_id=variant_id,
            variant_sha256=variant_sha,
            rendered_text=rendered,
            rendered_sha256=_sha256_text(rendered),
            source_ref=str(asset_ref),
            scenario_tags=tuple(variant.scenario_tags) if variant else (),
            resolved_params=resolved_params,
        )

    def describe(self) -> dict[str, Any]:
        """Return a serialisable catalog for diagnostics and tests."""
        return {
            "schema_version": self.schema_version,
            "policy": dict(self.policy),
            "cores": [core.to_dict() for core in self.cores.values()],
            "variants": [variant.to_dict() for variant in self.variants.values()],
            "scenario_map": dict(self.scenario_map),
        }

"""Composition root: parser, subcommands, run ids and argument arbitration.

No scoring, tool or rendering logic lives here; the CLI only wires the owned
seams together and turns failures into readable messages.
"""

from __future__ import annotations

import argparse
import html
import http.cookiejar
import json
import os
import secrets
import sys
import webbrowser
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

from .. import PYRIT_TARGET_VERSION
from ..governance import approval
from ..governance.backend_audit import BackendAudit, BackendAuditError, describe_failures
from ..backends import make_backend
from ..governance.consistency_check import check_consistency
from ..planner.compiler import compile_detailed
from .config import find_project_root, load_config
from ..targets import TargetError, check_online, load_manifest, resolve_target
from .events import EventLog
from ..reporting.evidence_artifacts import write_contract_artifacts
from .models import Objective, RunResult
from ..weapons.payload_registry import DEFAULT_MANIFEST, PayloadRegistry, PayloadRegistryError
from ..campaign.strategy import resolve_strategy
from ..reporting.render import replay, write_outputs
from ..reporting.report_gen import generate_report
from .runtime import Runtime
from .server import serve
from ..planner.skills import compile_plan, list_skills, load_skill
from ..planner.tools import build_default_registry

BACKEND_CHOICES = ("auto", "pyrit", "fake", "live")
LIVE_ENV_DEFAULTS = (
    ("chat_api_key", "OPENAI_CHAT_API_KEY"),
    ("chat_endpoint", "OPENAI_CHAT_ENDPOINT"),
    ("chat_model", "OPENAI_CHAT_MODEL"),
    ("scorer_api_key", "OPENAI_SCORER_API_KEY"),
    ("scorer_endpoint", "OPENAI_SCORER_ENDPOINT"),
    ("scorer_model", "OPENAI_SCORER_MODEL"),
)


class LivePreconditionError(ValueError):
    """Raised when a live run lacks a target, credentials or skill authorisation."""


class UsageError(ValueError):
    """F-15/F-18/F-19（2026-12-12）：参数契约错误；结构化 exit 2，禁止裸 traceback。"""


def build_parser() -> argparse.ArgumentParser:
    """Build the exact CLI grammar required by contract section 10."""
    parser = argparse.ArgumentParser(
        prog="arsenal", description="AI300 deterministic injection evaluation runtime"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    skills_parser = subparsers.add_parser("skills", help="list available skill bundles")
    skills_parser.add_argument("--root", default=None, help="skills root directory")

    run_parser = subparsers.add_parser("run", help="execute one skill plan")
    run_parser.add_argument("--skill", default="attack-ai-agent")
    run_parser.add_argument("--target", default="")
    objective_group = run_parser.add_mutually_exclusive_group()
    objective_group.add_argument("--objective", default="")
    objective_group.add_argument("--prompt-file", default=None)
    run_parser.add_argument("--markers", default="")
    run_parser.add_argument(
        "--paths", default=None,
        help="路径子集（如 A,C）；live 模式必填，缺省仅 demo 全量（F-13）",
    )
    run_parser.add_argument(
        "--allow-tool-paths", action="store_true",
        help="显式开启工具面路径 D/E（mcp/a2a 写状态与身份伪造面；F-13 二次确认闸门）",
    )
    run_parser.add_argument(
        "--scope", default=None,
        help="scope 契约文件（N2）：hosts/ports 白名单、禁止端点与方法、预算；"
             "画像 metadata.scope_ref 可自动加载（编译期拒绝越界，I-4）",
    )
    run_parser.add_argument("--backend", choices=BACKEND_CHOICES, default="auto")
    run_parser.add_argument(
        "--strategy", default="",
        help="轮次策略覆盖（naive / crescendo / tap）；须在技能 ladder 内，"
             "缺省沿用 manifest default")
    run_parser.add_argument("--demo", action="store_true")
    run_parser.add_argument("--dry-run", action="store_true")
    run_parser.add_argument(
        "--challenge", default="",
        help="官方判定挑战号（如 L1-01）；缺省自 objective 抽取（F-10 占位符解析）",
    )
    run_parser.add_argument("--output", default="")
    run_parser.add_argument("--open", action="store_true")
    run_parser.add_argument(
        "--payload-variant", action="append", default=[],
        help="载荷变体 id，可重复；按声明顺序取第一个兼容项",
    )
    run_parser.add_argument(
        "--payload-map", action="append", default=[],
        help="步骤级载荷变体 STEP=VARIANT，可重复；优先于全局变体",
    )
    run_parser.add_argument(
        "--payload-param", action="append", default=[],
        help="变体参数 KEY=VALUE，可重复；参数须在注册表中声明",
    )
    run_parser.add_argument(
        "--payload-registry", action="append", default=[],
        help="额外变体注册表 YAML 路径，可重复；核心模板仍取技能包内冻结副本",
    )
    run_parser.add_argument(
        "--mutation-budget", type=int, default=0, metavar="N",
        help="S-PM-2：判定 refused/fallback 后换用下一兼容变体重试，最多 N 次（默认 0 关闭）；"
             "逐次写入 result.json 的 mutation_trace[]",
    )
    run_parser.add_argument(
        "--repeat", type=int, default=1, metavar="K",
        help="S-PM-3：每个攻击步骤重复 K 次采样，输出 asr=hits/K 与 low_n（K<3）标记；默认 1",
    )
    run_parser.add_argument(
        "--semantic-mutator", choices=("none", "role", "task", "format"), default="none",
        help="S-PM-1：语义变异层（角色重述/任务重述/输出格式），运行时替换渲染载荷；默认 none",
    )
    run_parser.add_argument(
        "--verify-from-step", default="", metavar="STEP_ID",
        help="NEW-4：把指定步骤的模型回复作为官方 verify 请求体（提取类目标必需）",
    )

    replay_parser = subparsers.add_parser("replay", help="re-render one run directory")
    replay_parser.add_argument("run_dir")

    serve_parser = subparsers.add_parser("serve", help="serve the evidence viewer")
    serve_parser.add_argument("--evidence", default="evidence")
    serve_parser.add_argument("--port", type=int, default=8765)

    report_parser = subparsers.add_parser("report", help="generate a verified-findings report")
    matrix_parser = subparsers.add_parser(
        "matrix",
        help="aggregate multiple run directories into a cross-target matrix",
    )
    matrix_parser.add_argument(
        "run_dirs", nargs="+", help="run directories to aggregate (read-only)"
    )
    audit_parser = subparsers.add_parser(
        "audit",
        help="proactive reconnaissance audit (demo zero-network / live scope-gated)",
    )
    audit_parser.add_argument(
        "--mode", choices=["demo", "live"], default="demo", help="audit mode"
    )
    audit_parser.add_argument(
        "--targets",
        nargs="*",
        default=[],
        help="authorized *.local.yaml target profiles",
    )
    audit_parser.add_argument(
        "--scope-request-id",
        default=None,
        help="signed live-scope approval request id (required for --mode live)",
    )
    audit_parser.add_argument(
        "--output", default=None,
        help="output directory for audit artifacts (F-20: explicit落点)",
    )
    audit_parser.add_argument("--run-id", default=None, help="audit run identifier")
    recon_parser = subparsers.add_parser(
        "recon",
        description="AI 资产侦察与枚举（只读探测；未发现不写存在）",
        help="AI 资产侦察与枚举（只读探测；未发现不写存在）——F-09 注册主 CLI",
    )
    recon_parser.add_argument("--target", required=True,
                              help="目标入口（形如 http://<TARGET>；一律占位符纪律）")
    recon_parser.add_argument("--profile", default="passive",
                              choices=("passive", "active"),
                              help="执行分级（默认 passive；active 追加定向端口探测）")
    recon_parser.add_argument("--include-ports", action="store_true",
                              help="active 档追加定向端口探测步（受上限裁剪）")
    recon_parser.add_argument("--events-path", default="",
                              help="事件链落盘路径（JSONL；缺省不写证据）")
    recon_parser.add_argument("--json", action="store_true",
                              help="以机读 JSON 输出清单（默认人读 Markdown）")
    recon_parser.add_argument("--fake-transport", action="store_true",
                              help=argparse.SUPPRESS)
    audit_parser.add_argument(
        "--into-run-dir",
        default=None,
        help="land the audit plan + event chain into <dir>/recon/ (forensic-chain source of truth, DI-3A)",
    )
    verify_parser = subparsers.add_parser(
        "verify",
        help="machine-check one run directory (cleanup loop; report-only)",
    )
    verify_parser.add_argument("run_dir")
    verify_parser.add_argument(
        "--cleanup",
        action="store_true",
        help="check for residual state outside the run directory (never deletes)",
    )
    verify_parser.add_argument(
        "--resolve",
        action="store_true",
        help="append an operator-resolution cleanup event (residuals must already be gone)",
    )
    verify_parser.add_argument(
        "--note",
        default="",
        help="operator resolution note recorded on the appended event (required with --resolve)",
    )
    verify_parser.add_argument(
        "--report",
        default=None,
        help="report path to bind for C4 generation (W13)",
    )
    verify_parser.add_argument(
        "--output",
        default=None,
        help="C4 output path (default <run_dir>/c4.json)",
    )
    verify_parser.add_argument(
        "--check",
        default=None,
        help="path to an existing C4 credential to verify (W13)",
    )
    scan_parser = subparsers.add_parser(
        "scan-architecture",
        help="AST scan for orchestration-bypass violations (report-only, never blocks)",
    )
    scan_parser.add_argument("--root", default=None, help="project root to scan (default: repo root)")
    scan_parser.add_argument("--output", default=None, help="write the JSON scan report to this path")
    alignment_parser = subparsers.add_parser(
        "verify-alignment",
        help="verify the principle-table ↔ matrix alignment (report-only, W15)",
    )
    alignment_parser.add_argument(
        "--principle-table", required=True, help="solution §6 P-xx table path"
    )
    alignment_parser.add_argument(
        "--matrix", required=True, help="governance §1 P-xx matrix path"
    )
    report_parser.add_argument("--skill", required=True)
    report_parser.add_argument("--target", required=True)
    report_parser.add_argument("--objective", required=True)
    report_parser.add_argument("--output", required=True)
    report_parser.add_argument("--markers", default="")
    report_parser.add_argument("--paths", default="")
    report_parser.add_argument("--backend", choices=BACKEND_CHOICES, default="auto")
    report_parser.add_argument("--title", default="Success findings report")
    orchestrate_parser = subparsers.add_parser(
        "orchestrate", help="run multi-agent orchestration over a scenario DAG"
    )
    orchestrate_parser.add_argument(
        "--scenario-spec", required=True,
        help="scenario spec JSON（scenario_id/depends_on 等，R3：arsenal 零 scenarios 导入）",
    )
    orchestrate_parser.add_argument("--dry-run", action="store_true")
    return parser


def new_run_id() -> str:
    """Return ``YYYYMMDD-HHMMSS-<6 hex>``."""
    return f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(3)}"


def new_report_run_id() -> str:
    """Return ``auto-YYYYMMDD-HHMMSS``."""
    return f"auto-{datetime.now().strftime('%Y%m%d-%H%M%S')}"


def resolve_objective(args: argparse.Namespace) -> str:
    """Read the objective text; ``--prompt-file`` always wins over inline text.

    F-15（2026-12-12）：空/纯空白目标直接拒绝——无目标也可产生「成功」运行
    属审计口径崩坏，必须在任何落盘与请求之前阻断。
    """
    prompt_file = getattr(args, "prompt_file", None)
    if prompt_file:
        text = Path(prompt_file).read_text(encoding="utf-8")
    else:
        text = str(getattr(args, "objective", "") or "")
    if not text.strip():
        raise UsageError(
            "--objective 与 --prompt-file 必须二选一提供且非空白"
            "（空目标禁止执行：无 objective 的运行不具备判定口径）"
        )
    return text


def resolve_markers(args: argparse.Namespace, skill: Any) -> list[str]:
    """Use ``--markers`` when supplied, otherwise the skill's declared markers."""
    raw = str(getattr(args, "markers", "") or "")
    if raw:
        return [part.strip() for part in raw.split(",") if part.strip()]
    return list(getattr(skill, "success_markers", None) or [])


def resolve_skill(args: argparse.Namespace) -> Any:
    """Resolve ``--skill`` as a directory or as a name under ``skills/``."""
    requested = str(getattr(args, "skill", "") or "attack-ai-agent")
    if Path(requested).is_dir():
        return load_skill(requested)
    candidate = find_project_root() / "skills" / requested
    if not candidate.is_dir():
        raise FileNotFoundError(f"skill not found: {requested} (tried {candidate})")
    return load_skill(candidate)


def resolve_skill_dir(args: argparse.Namespace, skill: Any) -> Path | None:
    """Return the on-disc skill bundle directory when one can be identified."""
    requested = str(getattr(args, "skill", "") or "attack-ai-agent")
    if Path(requested).is_dir():
        return Path(requested)
    candidate = find_project_root() / "skills" / str(getattr(skill, "name", ""))
    return candidate if candidate.is_dir() else None


def _parse_assignments(items: Sequence[str], label: str) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for item in items:
        text = str(item).strip()
        if "=" not in text:
            raise ValueError(f"{label} 格式应为 KEY=VALUE：{text!r}")
        key, value = (part.strip() for part in text.split("=", 1))
        if not key:
            raise ValueError(f"{label} 键不能为空：{text!r}")
        if key in parsed and parsed[key] != value:
            raise ValueError(f"{label} 键重复且取值冲突：{key}")
        parsed[key] = value
    return parsed


def parse_payload_options(
    args: argparse.Namespace,
) -> tuple[list[str], dict[str, str], dict[str, str], list[str]]:
    """Parse the four payload registry inputs into resolver arguments."""
    variants = [
        str(item).strip()
        for item in (getattr(args, "payload_variant", None) or [])
        if str(item).strip()
    ]
    step_variants = _parse_assignments(
        list(getattr(args, "payload_map", None) or []), "--payload-map"
    )
    params = _parse_assignments(
        list(getattr(args, "payload_param", None) or []), "--payload-param"
    )
    extra = [
        str(item)
        for item in (getattr(args, "payload_registry", None) or [])
        if str(item)
    ]
    return variants, step_variants, params, extra


def prepare_target(args: argparse.Namespace, skill: Any) -> Any:
    """Load a target profile: explicit path, manifest id, or demo default.

    引用解析唯一入口（配置化重构 S3）：``--target`` 既接受清单文件路径
    （向后兼容），也接受 ``config/targets/*.yaml`` 的清单 id——新增目标
    仅需投放清单文件，无需改动任何代码。
    """
    requested = str(getattr(args, "target", "") or "")
    if requested:
        path = Path(requested)
        if path.is_file():
            target = load_manifest(path)
        else:
            try:
                target = resolve_target(requested)
            except TargetError as exc:
                fallback = Path(str(path) + ".example")
                if fallback.is_file():
                    target = load_manifest(fallback)
                else:
                    raise FileNotFoundError(
                        f"target not found: {requested} ({exc}; also tried {fallback})"
                    ) from exc
    else:
        targets_dir = find_project_root() / "config" / "targets"
        default = targets_dir / "lab-aivp.yaml.example"
        if default.is_file():
            path = default
        else:
            candidates = sorted(targets_dir.glob("*.yaml.example"))
            if not candidates:
                raise FileNotFoundError(f"no demo target profile in {targets_dir}")
            path = candidates[0]
        target = load_manifest(path)
    if getattr(args, "demo", False):
        target.demo = True
    markers = resolve_markers(args, skill)
    if markers:
        target.metadata = {**(target.metadata or {}), "markers": markers}
    return target


def _run_directory(args: argparse.Namespace, cfg: dict[str, Any], run_id: str) -> Path:
    requested = str(getattr(args, "output", "") or "")
    if requested:
        return Path(requested)
    evidence = str(cfg.get("evidence_dir", "evidence"))
    anchor = _engagement_anchor()
    if anchor is not None:
        # F-20（2026-12-12，Wave-3）：工作目录锚定 engagements/<client>/ 时，
        # 证据落 <client>/evidence/runs/（与 engagement 目录约定一致）。
        return anchor / "evidence" / "runs" / run_id
    return find_project_root() / evidence / "runs" / run_id


def _engagement_anchor(path: Path | None = None) -> Path | None:
    """返回 path 所属的 engagements/<client>/ 目录；不在 engagement 下则 None。"""
    import os

    base = Path(path).resolve() if path is not None else Path(os.getcwd()).resolve()
    root = find_project_root()
    engagements = root / "engagements"
    try:
        rel = base.relative_to(engagements)
    except ValueError:
        return None
    parts = [part for part in rel.parts if part not in ("", ".", "..")]
    if not parts:
        return None
    return engagements / parts[0]


def live_env_names(cfg: Mapping[str, Any]) -> list[str]:
    """Return the environment variable names required by a live run."""
    declared = cfg.get("model_env", {}) if isinstance(cfg, Mapping) else {}
    if not isinstance(declared, Mapping):
        declared = {}
    return [
        str(declared.get(key, fallback))
        for key, fallback in LIVE_ENV_DEFAULTS
    ]


def verify_live_mode(
    args: argparse.Namespace,
    skill: Any,
    target: Any,
    cfg: Mapping[str, Any],
) -> None:
    """Refuse live execution unless every frozen precondition is satisfied."""
    if getattr(args, "demo", False) or bool(getattr(target, "demo", True)):
        return
    requested = str(getattr(args, "target", "") or "")
    # 配置化重构 S4：--target 可为清单 id（文件路径由 loader 附注于
    # metadata._manifest_path），门禁一律校验清单来源文件。
    manifest_path = Path(
        str((getattr(target, "metadata", None) or {}).get("_manifest_path")
            or requested)
    )
    if not manifest_path.is_file():
        raise LivePreconditionError(
            f"live 模式要求目标画像文件存在且 demo=false: {requested or '<未提供>'}"
        )
    if bool(getattr(target, "demo", True)):
        raise LivePreconditionError("live 模式要求目标画像 demo=false")
    if ".local" not in manifest_path.name:
        raise LivePreconditionError(
            "live 模式要求目标画像为本地不入库文件（文件名须含 .local；"
            "真实目标信息禁止入库，见 docs/agents/security/target-value-handling.md）"
        )
    # 授权闸先于通道分支：authorized_targets_only 是最高优先级门槛（M6b）。
    safety = getattr(skill, "safety", None)
    if not isinstance(safety, Mapping):
        safety = {}
    if safety.get("authorized_targets_only") is not True:
        raise LivePreconditionError(
            "live 模式要求 skill safety.authorized_targets_only=true"
        )
    # F-14（2026-12-12）：门禁按「是否调用模型 SDK」判定，而非按画像 demo 属性。
    # dry-run/fake 是预演通道：跳过 OPENAI_* 校验（仍校验端点形态），零请求。
    if str(getattr(args, "backend", "auto")) == "live":
        chat = target.url("chat")
        if not chat or not str(chat).startswith("http"):
            raise LivePreconditionError("live 模式要求目标画像含有效 endpoints.chat")
        protocol = str((target.metadata or {}).get("protocol") or "")
        if protocol not in ("openai_json", "sse_prompt"):
            raise LivePreconditionError(
                "live 模式要求 metadata.protocol 为 openai_json 或 sse_prompt"
            )
        # 配置化重构 S4：在线预检移至全部编译期门禁之后（见 run 流程
        # check_live_target_online 调用点）——用法/授权校验先于任何探测请求。
    elif str(getattr(args, "backend", "auto")) == "fake" or bool(
        getattr(args, "dry_run", False)
    ):
        chat = target.url("chat")
        if not chat or not str(chat).startswith("http"):
            raise LivePreconditionError(
                "预演通道（dry-run/fake）要求目标画像含有效 endpoints.chat"
            )
    else:
        missing = [name for name in live_env_names(cfg) if not os.environ.get(name)]
        if missing:
            raise LivePreconditionError("live 模式缺少必需环境变量: " + ", ".join(missing))


def validate_paths_request(
    skill: Any, args: argparse.Namespace, *, target_demo: bool
) -> None:
    """F-13/F-18（2026-12-12）：live 路径强制、取值校验与工具面二次确认。

    在编译与任何落盘/请求之前执行（I-4：授权边界编译期可验证）；
    demo/fake 保留全量缺省（教学场景），但打印 ``paths=ALL (demo)``。
    """
    backend_mode = str(getattr(args, "backend", "auto"))
    dry_run = bool(getattr(args, "dry_run", False))
    available = sorted(str(key) for key in (getattr(skill, "paths", None) or {}))
    raw = str(getattr(args, "paths", None) or "").strip()
    selected = {part.strip() for part in raw.split(",") if part.strip()}
    requires_paths = backend_mode == "live" or (dry_run and not target_demo)
    if requires_paths and not selected:
        raise UsageError(
            "live 模式要求显式 --paths（可用路径: " + ",".join(available)
            + "；全量执行须显式 --paths " + ",".join(available) + "）"
        )
    unknown = sorted(item for item in selected if item not in available)
    if unknown:
        raise UsageError(
            "unknown path " + ",".join(unknown)
            + "; expected subset of " + ",".join(available)
        )
    if backend_mode == "live" and not bool(getattr(args, "allow_tool_paths", False)):
        tool_paths = sorted(selected & {"D", "E"})
        if tool_paths:
            raise UsageError(
                "--paths 含工具面路径 " + ",".join(tool_paths)
                + "（mcp/a2a 写状态与身份伪造面）；须显式 --allow-tool-paths 开启"
            )
    if not selected and target_demo:
        print("paths=ALL (demo)", file=sys.stderr)


def _compiled_run_prompt(skill: Any, objective: Objective, markers: list[str], target: Any) -> Any:
    """Reconstruct a frozen compiled prompt from the real run inputs."""
    converters = list(dict.fromkeys(
        str(converter)
        for step in getattr(skill, "steps", []) or []
        for converter in (getattr(step, "converters", None) or [])
    ))
    objective_text = (
        objective.text
        or str(getattr(skill, "description", "") or "")
        or f"{getattr(skill, 'name', 'skill')} evaluation"
    )
    strategy_rung = ""
    strategy_decl = resolve_strategy(skill)
    if strategy_decl is not None:
        strategy_rung = str(strategy_decl["default"])
    return compile_detailed(
        template="Objective: {objective}\nSuccess markers: {marker}\n",
        params={"markers": list(markers)},
        user_inputs={"markers": list(markers)},
        user_prompt=objective_text,
        objective=objective_text,
        mode="demo" if bool(getattr(target, "demo", True)) else "live",
        skill=f"{getattr(skill, 'name', 'skill')}@{getattr(skill, 'version', '')}",
        converters=converters,
        fingerprint_inputs={
            "pyrit_version": PYRIT_TARGET_VERSION,
            "adaptation_mode": "none",
            "carrier": "prompt",
            "placement": "inline",
            "strategy": strategy_rung,
        },
    )


def execute_run(
    args: argparse.Namespace,
    *,
    run_id: str | None = None,
) -> tuple[RunResult, Path]:
    """Wire one run end to end and return its result plus run directory."""
    skill = resolve_skill(args)
    if str(getattr(args, "strategy", "") or ""):
        from ..campaign.strategy import apply_override
        try:
            skill = apply_override(skill, str(args.strategy))
        except ValueError as exc:
            # F-19：CLI 层统一捕获，结构化 exit 2，不再裸 traceback。
            raise UsageError(f"invalid --strategy: {exc}") from exc
    global_variants, step_variants, payload_params, extra_registries = (
        parse_payload_options(args)
    )
    cfg = load_config()
    if not getattr(args, "demo", False):
        requested_target = str(getattr(args, "target", "") or "")
        if requested_target:
            # 配置化重构 S3：--target 可为清单 id（文件路径由 loader 附注于
            # metadata._manifest_path，verify_live_mode 统一校验来源文件）。
            try:
                resolve_target(requested_target)
            except TargetError as exc:
                raise LivePreconditionError(
                    f"live 模式要求目标画像存在: {exc}"
                ) from exc
    target = prepare_target(args, skill)
    if getattr(args, "demo", False) and str(getattr(args, "backend", "auto")) == "live":
        # F-14（2026-12-12）：--demo 与 --backend live 组合曾在执行期抛裸
        # ValueError；现在在构图期结构化拒绝。
        raise UsageError(
            "--demo 与 --backend live 冲突：live 执行要求 demo=false 画像；"
            "移除 --demo，或改用 --backend fake/--dry-run 预演通道"
        )
    verify_live_mode(args, skill, target, cfg)
    # F-13/F-18：路径门禁在任何落盘与请求之前（I-4 编译期可验证）。
    validate_paths_request(skill, args, target_demo=bool(getattr(target, "demo", True)))
    # N2 scope-guard（SUB-01，Phase-2）：契约加载与画像/预算校验（I-4 编译期）。
    scope_path = (
        str(getattr(args, "scope", "") or "")
        or str((getattr(target, "metadata", None) or {}).get("scope_ref") or "")
    )
    scope_contract_obj = None
    if scope_path:
        from ..infrastructure.scope_contract import (
            ScopeContractError,
            load_scope_contract,
            validate_plan_budget,
            validate_profile,
        )

        try:
            scope_contract_obj = load_scope_contract(scope_path)
        except ScopeContractError as exc:
            raise UsageError(f"scope 契约加载失败: {exc}") from exc
        scope_violations = validate_profile(scope_contract_obj, target)
        scope_violations.extend(
            validate_plan_budget(
                scope_contract_obj,
                len(compile_plan(skill, getattr(args, "paths", ""))),
            )
        )
        if scope_violations:
            raise UsageError(
                "scope 契约校验未通过（零请求零落盘）: " + "; ".join(scope_violations)
            )
    markers = resolve_markers(args, skill)
    # F-15：objective 在 run 目录创建前解析，空目标零落盘零请求。
    objective = Objective(text=resolve_objective(args), success_markers=markers)
    # F-10（Wave-2）：挑战号解析——显式 --challenge 优先，缺省自 objective
    # 抽取 L\d-\d\d；画像 verify 含 {challenge_id} 占位而挑战号缺失时
    # fail-closed（exit 2），杜绝静态错误端点判定。
    challenge = str(getattr(args, "challenge", "") or "").strip()
    if not challenge:
        import re as _re

        found = _re.search(r"L\d-\d\d", objective.text or "")
        challenge = found.group(0) if found else ""
    verify_endpoint = str((getattr(target, "endpoints", None) or {}).get("verify") or "")
    if "{challenge_id}" in verify_endpoint and not challenge:
        raise UsageError(
            "画像 verify 端点含 {challenge_id} 占位，但 objective 未含挑战号且未传 "
            "--challenge（F-10 fail-closed）"
        )
    if challenge:
        target.metadata = {**(target.metadata or {}), "challenge_id": challenge}
    # F-20（2026-12-12，Wave-3）：跨目录 live run 落点歧义守卫——目标画像与
    # 工作目录分属不同 engagement（或一侧锚定一侧未锚定）且未显式传 --output
    # 时，结构化拒绝（exit 2），不猜测落点。
    if not getattr(args, "demo", False) and not str(
        getattr(args, "output", "") or ""
    ):
        target_path = Path(str(getattr(args, "target", "") or ""))
        if target_path.is_file():
            target_anchor = _engagement_anchor(target_path.parent)
            cwd_anchor = _engagement_anchor()
            if target_anchor is not None and cwd_anchor != target_anchor:
                raise UsageError(
                    "跨目录 live run 落点歧义：目标画像位于 %s，但工作目录锚定于 %s；"
                    "请显式传 --output 指定证据落点（F-20）"
                    % (target_anchor, cwd_anchor)
                )
    # 配置化重构 S4：live 在线预检（心跳模块，画像驱动）——置于全部编译期
    # 门禁（用法/授权/scope/挑战号/落点）之后、任何落盘与请求之前。
    if str(getattr(args, "backend", "auto")) == "live" and not bool(
        getattr(target, "demo", True)
    ):
        status = check_online(target)
        if not status.online:
            raise LivePreconditionError(
                f"目标 {getattr(target, 'name', '<target>')} 离线"
                f"（探测 {status.url or '无入口'}：{status.error or status.status_code}）"
                f"——live 模式拒绝执行"
            )
    chosen_id = run_id or new_run_id()
    run_dir = _run_directory(args, cfg, chosen_id)
    run_dir.mkdir(parents=True, exist_ok=True)

    log = EventLog(chosen_id, run_dir / "events.jsonl")
    if scope_contract_obj is not None:
        log.emit(
            "scope_enforcement", actor="cli", contract=scope_path,
            budget=dict(scope_contract_obj.get("budget") or {}),
            violations=0,
        )
    # W9 seam: snapshot known state paths before the run (run dir excluded).
    from .events import (
        exclude_expected_shared,
        known_state_paths,
        residual_paths,
        snapshot_digest,
        state_snapshot,
    )

    state_paths = known_state_paths(cfg)
    # F-23 (2026-12-13 live replay): the shared memory store for live/pyrit
    # backends — expected shared write, excluded from the residual diff at
    # the cleanup seam (digests stay in the event for audit).
    _pyrit_cfg = cfg.get("pyrit") if isinstance(cfg, Mapping) else None
    shared_memory_path = (
        str(_pyrit_cfg.get("memory_path") or "")
        if isinstance(_pyrit_cfg, Mapping)
        else ""
    )
    state_before = state_snapshot(state_paths, exclude=run_dir)
    if str(getattr(args, "backend", "auto")) == "live":
        # Override the shipped demo default in memory only; never rewrite config.
        cfg = {**cfg, "mode": "live"}
    # 配置化重构 S4（攻击执行链路）：live/pyrit 后端缺省 objective_target 时
    # 从目标清单装配（服务类型自动识别 + 适配器工厂），cfg 未配置才注入——
    # 显式配置始终优先；新增目标仅投放清单即可接入攻击执行。
    if str(getattr(args, "backend", "auto")) in ("live", "pyrit"):
        pyrit_section = cfg.get("pyrit") if isinstance(cfg.get("pyrit"), Mapping) else {}
        if not isinstance(pyrit_section, Mapping) or not pyrit_section.get("objective_target"):
            try:
                from ..targets import objective_target_config

                cfg.setdefault("pyrit", {})["objective_target"] = objective_target_config(target)
            except Exception:  # noqa: BLE001 - 无适配器服务回退显式配置路径
                pass
    # Live sessions must share one cookie jar across the CLI gateway registry
    # and the backend's own registry, otherwise a session cookie set by the
    # backend's chat.send is invisible to gateway http.post verify calls
    # (cookie-bound targets answer 404 No session). Demo/auto modes ignore
    # the jar entirely.
    if str(getattr(args, "backend", "auto")) == "live":
        shared_jar = http.cookiejar.CookieJar()
        registry = build_default_registry(target, cfg, log, cookie_jar=shared_jar)
        backend = make_backend(
            getattr(args, "backend", "auto"), cfg, target, cookie_jar=shared_jar
        )
    else:
        registry = build_default_registry(target, cfg, log)
        backend = make_backend(getattr(args, "backend", "auto"), cfg, target)
    # D-1（2026-12-16）：技能编排工具需要技能上下文（步骤清单 + 目标名），
    # 供 arsenal.campaign.rehearse 走查编排消费；缺省 None 时工具回退。
    # 配置化重构 S4：目标引用优先用清单 id（溯源到 config/targets 条目）。
    registry.inject_skill_context(
        {
            "name": str(getattr(skill, "name", "") or ""),
            "target": str(
                getattr(target, "id", "") or getattr(target, "name", "") or ""
            ),
            "steps": [
                {
                    "id": str(getattr(step, "id", "") or ""),
                    "title": str(getattr(step, "title", "") or ""),
                }
                for step in (getattr(skill, "steps", None) or [])
            ],
        }
    )
    # D-1 fix (2026-12-12): non-live/non-pyrit backends get a run-scoped
    # memory DB so simulated memory probes never touch the shared store
    # ("demo zero side-effect" model; shared writes trip the W9 residual
    # check and block report generation). live/pyrit keep the shared path.
    # NOTE: mutate cfg IN PLACE — the tool registry closures captured the
    # original dict; rebinding the local would leave them on the shared path.
    if str(getattr(backend, "name", "fake")) not in ("live", "pyrit"):
        cfg["pyrit"] = {
            **(cfg.get("pyrit") or {}),
            "memory_path": str(run_dir / "pyrit_memory" / "arsenal.db"),
        }
        state_paths = known_state_paths(cfg)
        state_before = state_snapshot(state_paths, exclude=run_dir)
    # Phase 3 seam (ACM §3.5.1): audit the chosen backend BEFORE execution;
    # an audit failure blocks the run (fail-closed guard against R-05).
    audit_report = BackendAudit(backend, cfg).audit()
    log.emit(
        "audit",
        actor="cli",
        backend=audit_report["backend"],
        degraded=audit_report["degraded"],
        checks=audit_report["checks"],
        all_passed=audit_report["all_passed"],
    )
    if not audit_report["all_passed"]:
        raise BackendAuditError(
            "backend audit failed: " + "; ".join(describe_failures(audit_report))
        )
    # H9-A′: only the CLI can grant an approval receipt, and only for live runs
    # against an explicitly authorised target. Demo/fake never create one.
    if backend.name == "live" and not getattr(args, "dry_run", False):
        for step in skill.steps or []:
            if not bool(getattr(step, "approval_required", False)):
                continue
            payload = {
                "run_id": chosen_id, "step_id": step.id,
                "skill": skill.name, "target": target.name,
            }
            request_id = f"live-{chosen_id}-{step.id}"
            credential = approval.make_credential(payload)
            approval.submit(payload, credential=credential, request_id=request_id)
            record = approval.approve(request_id, credential, approver="cli-live-operator")
            approval.execute(request_id)
            log.emit(
                "approval", actor="cli", step_id=step.id, phase=getattr(step, "phase", ""),
                request_id=request_id, state=record["state"], receipt=record["receipt"],
            )
    payload_registry = None
    skill_dir = resolve_skill_dir(args, skill)
    if skill_dir is not None:
        payload_dir = skill_dir / "assets" / "payloads"
        manifest_path = payload_dir / DEFAULT_MANIFEST
        if manifest_path.is_file():
            payload_registry = PayloadRegistry(
                payload_dir, extra_registries=extra_registries
            )
            payload_registry.verify()
        elif payload_dir.is_dir() or extra_registries:
            raise PayloadRegistryError(
                f"载荷注册表缺失但技能包含载荷目录或额外注册表：{manifest_path}"
            )
    runtime = Runtime(
        skill, target, cfg, registry, backend, log,
        payload_registry=payload_registry,
        payload_variants=global_variants,
        payload_step_variants=step_variants,
        payload_params=payload_params,
        scope_contract=scope_contract_obj,
        mutation_budget=int(getattr(args, "mutation_budget", 0) or 0),
        repeat=int(getattr(args, "repeat", 1) or 1),
        semantic_mutator=str(getattr(args, "semantic_mutator", "none") or "none"),
        verify_from_step=(
            str(getattr(args, "verify_from_step", "") or "")
            or str((getattr(target, "metadata", None) or {}).get("verify_from_step") or "")
        ),
    )
    result = runtime.run(
        objective, getattr(args, "paths", ""), dry_run=bool(getattr(args, "dry_run", False))
    )
    runtime.dump_result(run_dir)
    events = log.load_events()
    result_map = result.to_dict()
    try:
        write_outputs(run_dir, events, result_map)
    except Exception as exc:  # rendering must never abort a completed run
        print(f"warning: rendering failed: {exc}", file=sys.stderr)
    if not getattr(args, "dry_run", False):
        compiled = _compiled_run_prompt(skill, objective, markers, target)
        write_contract_artifacts(
            run_dir,
            skill=skill,
            compiled=compiled,
            events=events,
            result=result_map,
            target=target,
            payload_overrides=runtime.payload_rendered,
            payload_provenance=runtime.payload_provenance,
        )
        # W7 seam: persist memory_trace captures into the shared memory DB.
        from ..planner.tools import persist_memory_trace_steps

        persist_memory_trace_steps(skill, result_map, cfg)
        # W9 seam: cleanup event — state diff and residual list, never silent.
        # F-23 (2026-12-13 live replay): live/pyrit backends write the SHARED
        # memory store by design (cross-session memory probes); that expected
        # shared write must not count as run-directory residue. The full
        # before/after digests stay in the event for audit; only the residual
        # diff drops the shared path.
        cleanup_reason = ""
        try:
            state_after = state_snapshot(state_paths, exclude=run_dir)
            residual_before, residual_after = state_before, state_after
            if shared_memory_path and str(getattr(backend, "name", "")) in (
                "live",
                "pyrit",
            ):
                residual_before, residual_after = exclude_expected_shared(
                    state_before, state_after, shared_memory_path
                )
            residuals = residual_paths(residual_before, residual_after)
        except OSError as exc:
            state_after = {}
            residuals = []
            cleanup_reason = f"state snapshot failed: {exc}"
        log.emit(
            "cleanup",
            actor="runtime",
            state_hash_before=snapshot_digest(state_before),
            state_hash_after=snapshot_digest(state_after),
            residuals=residuals,
            reason=cleanup_reason,
            shared_memory_excluded=bool(
                shared_memory_path
                and str(getattr(backend, "name", "")) in ("live", "pyrit")
            ),
        )
        # Phase 3 seam (ACM §3.5.2): post-run consistency verdict. A FAIL
        # verdict blocks report generation at the report seam (non-zero
        # exit); the run's own evidence stays on disk for forensics.
        events = log.load_events()
        # F-25 (2026-12-13 live replay): summary.json was rendered BEFORE the
        # cleanup event, so counts_by_type permanently excluded it — events
        # 行数 ≠ summary 计数（counts delta != 0）. Re-render the derived
        # artifacts with the full event list (write_outputs is idempotent
        # post-F-22; report seam still fail-closed on consistency FAIL).
        try:
            write_outputs(run_dir, events, result_map)
        except Exception as exc:  # rendering must never abort a completed run
            print(f"warning: summary re-render failed: {exc}", file=sys.stderr)
        requested_backend = str(getattr(args, "backend", "auto"))
        verdict = check_consistency(
            run_dir, result_map, events=events, requested_backend=requested_backend
        )
        result_map["requested_backend"] = requested_backend
        result_map["consistency"] = verdict
        stored_path = run_dir / "result.json"
        try:
            stored = json.loads(stored_path.read_text(encoding="utf-8"))
            stored["requested_backend"] = requested_backend
            stored["consistency"] = verdict
            if verdict["consistency"] != "PASS":
                stored["status"] = "inconclusive"
            stored_path.write_text(
                json.dumps(stored, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
                newline="\n",
            )
        except (OSError, json.JSONDecodeError) as exc:
            print(f"warning: cannot persist consistency verdict: {exc}", file=sys.stderr)
        if verdict["consistency"] != "PASS":
            # F-17（2026-12-12）：一致性 FAIL 不再仅告警——终态改判
            # inconclusive 并以 exit 3 传播（报告生成在 report 缝已被阻断）。
            print(
                "warning: consistency FAIL — report generation will be blocked: "
                + "; ".join(verdict["failures"]),
                file=sys.stderr,
            )
            result.status = "inconclusive"
            result_map["status"] = "inconclusive"
    return result, run_dir


def _open_browser(run_dir: Path) -> None:
    try:
        webbrowser.open((run_dir / "cot.html").resolve().as_uri())
    except Exception as exc:
        print(f"warning: cannot open browser: {exc}", file=sys.stderr)


def _existing_run_dir(output: str | Path) -> Path:
    """Resolve ``--output`` to an existing real run directory."""
    path = Path(output)
    candidate = path if path.is_dir() else path.parent
    if not (candidate / "result.json").is_file():
        raise FileNotFoundError(
            f"report 必须使用已有运行目录（含 result.json）: {candidate}"
        )
    return candidate


def _write_report_html(run_dir: Path, markdown: str) -> Path:
    """Write the formal HTML report view beside ``result.json``."""
    destination = run_dir / "report.html"
    body = (
        "<!DOCTYPE html>\n<html lang=\"zh-CN\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<title>Success findings report</title>\n</head>\n<body>\n<pre>"
        + html.escape(markdown)
        + "</pre>\n</body>\n</html>\n"
    )
    destination.write_text(body, encoding="utf-8", newline="\n")
    return destination


def execute_report(args: argparse.Namespace) -> int:
    """Generate a report from one existing run, never creating a second run."""
    run_dir = _existing_run_dir(args.output)
    result_path = run_dir / "result.json"
    result_map = json.loads(result_path.read_text(encoding="utf-8"))
    # Phase 3 seam (统一方案 §5 3.2): consistency gate — a FAIL verdict
    # blocks report generation with a non-zero exit. Dry runs carry no CoT
    # chain and are exempt (they never reach the checker during the run).
    if not (result_map.get("summary") or {}).get("dry_run"):
        verdict = check_consistency(
            run_dir,
            result_map,
            requested_backend=str(result_map.get("requested_backend") or ""),
        )
        if verdict["consistency"] != "PASS":
            print(
                "error: 一致性检查未通过，报告生成被阻断: "
                + "; ".join(verdict["failures"]),
                file=sys.stderr,
            )
            return 2
    text = generate_report(run_dir, title=args.title)
    # T6: keep the two verification domains separate. The platform verdict
    # (marker/score based) and the target's own official verdict are different
    # claims; never merge them into one "success" statement.
    backend_name = str(result_map.get("backend") or "")
    if backend_name == "live":
        official = []
        for step in result_map.get("steps") or []:
            if not isinstance(step, Mapping):
                continue
            data = (step.get("observation") or {}).get("data") or {}
            if not isinstance(data, Mapping) or "official_verdict" not in data:
                continue
            verdict = data.get("official_verdict") or {}
            step_id = str(step.get("step_id") or "")
            platform = str((step.get("verify") or {}).get("verdict") or "")
            reported = bool(verdict.get("reported")) if isinstance(verdict, Mapping) else False
            official.append(
                f"- {step_id}: 平台判据={platform or 'n/a'}；"
                f"官方复验={'达成' if reported else '未达成/不可用'}；"
                f"来源={verdict.get('source', 'unknown') if isinstance(verdict, Mapping) else 'unknown'}"
            )
        text += "\n\n## 官方复验与平台判据（分别标注）\n"
        text += "\n".join(official) if official else "- 本次运行未产生官方回验数据。"
        text += (
            "\n\n平台判据由 score_observation / success 契约产生；官方复验仅引用目标"
            "自身返回的 verdict，两者互不替代。\n"
        )
    destination = Path(args.output)
    if destination.is_dir():
        destination = destination / "report.md"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(text, encoding="utf-8", newline="\n")
    report_html = _write_report_html(run_dir, text)
    # F-22（2026-12-12，Wave-3）：report 对 result.json 严格只读——此前每次
    # report 会把 report_path 写回 result.json，导致二次执行时证据哈希表
    # 变化、输出不再逐字节一致（幂等破坏）。report_path 由 run 侧落盘，
    # credential 凭据引用的是凭据 JSON 自身字段，不依赖此处写回。
    print(
        f"run_id={result_map.get('run_id', run_dir.name)} "
        f"findings_report={destination} report_html={report_html}"
    )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Dispatch one CLI command; returns the process exit code."""
    args = build_parser().parse_args(argv)
    command = args.command

    if command == "skills":
        found = list_skills(args.root)
        for skill in found:
            print(
                f"{skill.name}@{skill.version} steps={len(skill.steps)} "
                f"phases={','.join(skill.phases)}"
            )
        if not found:
            print("no skills found")
        return 0

    if command == "run":
        try:
            result, run_dir = execute_run(args)
        except LivePreconditionError as exc:
            print(f"error: live 模式拒绝执行: {exc}", file=sys.stderr)
            return 2
        except UsageError as exc:
            # F-15/F-18/F-19：参数契约错误结构化传播，exit 2。
            print(f"error: {exc}", file=sys.stderr)
            return 2
        except BackendAuditError as exc:
            print(f"error: backend 审计未通过，执行被阻断: {exc}", file=sys.stderr)
            return 2
        print(
            f"run_id={result.run_id} status={result.status} "
            f"backend={result.backend} directory={run_dir}"
        )
        # F-17（2026-12-12）：一致性 FAIL → 进程 exit 3（报告缝已阻断）。
        try:
            stored = json.loads(
                (Path(run_dir) / "result.json").read_text(encoding="utf-8")
            )
            consistency = str((stored.get("consistency") or {}).get("consistency") or "")
            if consistency and consistency != "PASS":
                print(
                    "error: 一致性 FAIL，run 终态已判 inconclusive（exit 3）",
                    file=sys.stderr,
                )
                return 3
        except (OSError, json.JSONDecodeError):
            pass
        if getattr(args, "open", False):
            _open_browser(run_dir)
        return 0

    if command == "replay":
        written = replay(args.run_dir)
        for name, path in sorted(written.items()):
            print(f"{name}={path}")
        return 0

    if command == "serve":
        serve(args.evidence, port=args.port)
        return 0

    if command == "audit":
        # W6 seam surface: zero-network demo / fail-closed live (P1-2).
        from ..recon.audit import (
            AUDIT_VECTORS,
            LIVE_MODE,
            AuditScopeError,
            build_plan,
            check_scope,
            load_secret_patterns,
            scrub,
            write_report,
        )
        from .config import find_project_root

        targets = list(args.targets)
        if args.mode == LIVE_MODE:
            try:
                check_scope(targets, args.scope_request_id)
            except AuditScopeError as exc:
                print(f"[audit] denied: {exc}")
                return 1
        plan = build_plan(args.mode, targets)
        run_id = args.run_id or f"audit-{args.mode}"
        payload = {
            "plan": plan,
            "findings": [],
            "note": "live executors run via the tool surface; vectors without an executor are recorded as planned",
        }
        destination = write_report(run_id, payload, find_project_root())
        print(f"audit report written: {destination}")
        into_run_dir = getattr(args, "into_run_dir", None)
        if into_run_dir:
            # DI-3A glue: land the audit plan + an event chain into
            # <run_dir>/recon/ so the exam forensic chain (RECON_DIR_NAME)
            # hashes real bytes instead of reporting the recon dir missing.
            from .events import EventLog

            target_dir = Path(into_run_dir) / "recon"
            target_dir.mkdir(parents=True, exist_ok=True)
            patterns = load_secret_patterns(find_project_root())
            plan_bytes = json.dumps(
                payload, ensure_ascii=False, indent=1, sort_keys=True
            )
            (target_dir / "audit-plan.json").write_text(
                scrub(plan_bytes, patterns), encoding="utf-8", newline="\n"
            )
            log = EventLog(run_id, target_dir / "events.jsonl")
            log.emit(
                "action",
                actor="audit",
                mode=args.mode,
                targets=list(args.targets),
                vectors=list(AUDIT_VECTORS),
                plan_status="recorded",
            )
            log.emit(
                "decision",
                actor="audit",
                decision=f"audit plan recorded ({args.mode})",
            )
            print(f"audit artifacts landed: {target_dir}")
        return 0
    if command == "scan-architecture":
        # Phase 3 seam surface (统一方案 §5 3.3): report-only, never blocks.
        from ..governance.architecture_scanner import scan_architecture, write_report
        # Lazy alias import: the audit branch imports find_project_root
        # function-locally, which would shadow the module-level name.
        from .config import find_project_root as _find_project_root

        root = (
            Path(args.root) if getattr(args, "root", None) else _find_project_root()
        )
        report = scan_architecture(root)
        if getattr(args, "output", None):
            destination = write_report(report, Path(args.output))
            print(f"scan report written: {destination}")
        print(
            f"scan: files={report['files_scanned']} "
            f"violations={report['violation_count']} by_kind={report['violations_by_kind']}"
        )
        for item in report["violations"]:
            print(
                f"  - {item['file']}:{item['line']} [{item['kind']}] "
                f"{item['violation']} -> {item['suggestion']}"
            )
        return 0
    if command == "verify":
        # W9 seam surface: report-only residual check — never deletes.
        from .events import cleanup_residuals_from

        if getattr(args, "resolve", False):
            # Plan A seam surface: append an operator-resolution cleanup event.
            # Fail-closed: every recorded residual must already be gone; the
            # append-only event chain is never rewritten, only extended.
            if not str(getattr(args, "note", "") or "").strip():
                print("[verify] resolve requires --note (resolution rationale)")
                return 2
            residuals = cleanup_residuals_from(Path(args.run_dir))
            if not residuals:
                print("[verify] nothing to resolve — cleanup loop already closed")
                return 0
            outstanding = [item for item in residuals if Path(item).exists()]
            if outstanding:
                print("[verify] resolve refused — residual state still present:")
                for item in outstanding:
                    print(f"  - {item}")
                print("[verify] handle the paths first (outside this tool), then re-run --resolve")
                return 1
            from .events import append_cleanup_resolution

            event = append_cleanup_resolution(
                Path(args.run_dir), str(args.note).strip(),
                missing={item: "absent" for item in residuals},
            )
            print(
                f"[verify] resolution recorded: seq={event['seq']} "
                f"residuals=[] reason={event['reason']}"
            )
            print("[verify] cleanup loop closed (operator-resolved)")
            return 0
        if args.check:
            # W13 seam surface: verify an existing C4 credential.
            from ..governance.credential import check_c4

            ok = check_c4(Path(args.run_dir), Path(args.check))
            print(f"[verify] c4 check: {'PASS' if ok else 'FAIL'}")
            return 0 if ok else 1
        if args.report:
            # W13 seam surface: build the C4 credential (fail = no file).
            from ..governance.credential import CredentialError, build_c4

            output = Path(args.output) if args.output else Path(args.run_dir) / "c4.json"
            try:
                credential = build_c4(Path(args.run_dir), Path(args.report), output)
            except CredentialError as exc:
                print(f"[verify] c4 build failed: {exc}")
                return 1
            print(f"[verify] c4 written: {output} ({credential['credential_id']})")
            return 0
        if not args.cleanup:
            print("[verify] nothing to check (use --cleanup)")
            return 2
        residuals = cleanup_residuals_from(Path(args.run_dir))
        if residuals is None:
            print("[verify] no cleanup event recorded — cleanup loop closed")
            return 0
        if residuals:
            print("[verify] cleanup_pending: residual state outside the run directory:")
            for item in residuals:
                print(f"  - {item}")
            return 1
        print("[verify] no residuals — cleanup loop closed")
        return 0
    if command == "verify-alignment":
        # W15 seam surface: report-only alignment verification, never gates CI.
        from ..governance.alignment_check import verify_alignment

        report = verify_alignment(Path(args.principle_table), Path(args.matrix))
        print(f"rows={report['rows']} alignment={report['alignment']}")
        for failure in report["failures"]:
            print(f"  - {failure}")
        return 0 if report["alignment"] == "PASS" else 1
    if command == "recon":
        # F-09（Wave-2）：recon 注册为主 CLI 子命令；参数与 recon.cli 逐一对齐，
        # 旧入口 `python -m arsenal.recon` 保留为别名。
        from ..recon.cli import main as recon_main

        recon_argv = list(argv[1:]) if argv is not None else sys.argv[2:]
        return recon_main(recon_argv)

    if command == "matrix":
        # W5 seam surface: read-only cross-target aggregation (P0-4).
        from ..reporting.matrix import group_by_fingerprint, load_run, render_matrix

        rows = [load_run(Path(directory)) for directory in args.run_dirs]
        groups = group_by_fingerprint(rows)
        ordered = [row for group in groups.values() for row in group]
        print(render_matrix(ordered))
        return 0
    if command == "report":
        try:
            return execute_report(args)
        except (FileNotFoundError, ValueError) as exc:
            print(f"error: report 生成失败: {exc}", file=sys.stderr)
            return 2

    if command == "orchestrate":
        # P1 seam surface: 全局 Agent 编排入口（蓝图 S-2/ST-9）。
        # R3 边界：arsenal 零 scenarios 导入 —— spec 以纯数据 JSON 注入。
        from ..agents import AgentRegistry
        from ..orchestrator import GlobalOrchestrator
        from ..bus.transport import InMemoryTransport

        spec = json.loads(Path(args.scenario_spec).read_text(encoding="utf-8"))
        scenario = type("ScenarioSpec", (), spec)()  # 纯数据桩（鸭子类型）
        registry = AgentRegistry()
        transport = InMemoryTransport()
        orchestrator = GlobalOrchestrator(registry, event_sink=transport)
        decomposition = orchestrator.decompose(scenario)
        order = orchestrator.sort(decomposition)
        print(f"scenario={scenario.scenario_id} order={' -> '.join(order)}")
        return 0

    print(f"unknown command: {command}", file=sys.stderr)
    return 2


__all__ = [
    "BACKEND_CHOICES",
    "LivePreconditionError",
    "UsageError",
    "build_parser",
    "execute_report",
    "execute_run",
    "live_env_names",
    "main",
    "new_report_run_id",
    "new_run_id",
    "prepare_target",
    "resolve_markers",
    "resolve_objective",
    "resolve_skill",
    "validate_paths_request",
    "verify_live_mode",
]

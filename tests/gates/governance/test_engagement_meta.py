# -*- coding: utf-8 -*-
"""Engagement 元数据与动态发现门禁（engagements 动态批次）。

覆盖：
- 现存 a/b 元数据：id 唯一且匹配冻结格式；dir_name 与实际目录一致；
- 动态发现：list_engagements 在真实仓库根只发现 {a, b}（排除 template），
  且在临时根上随 engagement.yaml 增删而增删；
- rename：id/slug 稳定，仅 dir_name 变化；
- 产品代码字面量扫描：scripts/engagements/*.py 禁止出现具体客户路径字面量；
- archive E-06 合规门：UNSIGNED + kind=report 拒绝（退出码 3）且不落任何文件；
- new.py：保留名/非法 slug 拒绝；合法 slug 建目录并写出带生成 id 的元数据；
- .gitignore R6a 四个模式各出现恰好一次（去重后不丢失覆盖）。
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

SCRIPTS_DIR = Path(__file__).resolve().parents[3] / "scripts"
REPO_ROOT = SCRIPTS_DIR.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.engagements import archive as archive_mod  # noqa: E402
from scripts.engagements import meta as meta_mod  # noqa: E402
from scripts.engagements import new as new_mod  # noqa: E402
from scripts.engagements import rename as rename_mod  # noqa: E402

ID_RE = re.compile(r"^eng-\d{8}-[0-9a-f]{4}$")
CLIENT_LITERAL_RE = re.compile(r"engagements/(a|b|c|template)/")
R6A_PATTERNS = (
    "engagements/*/targets/*.local.yaml",
    "engagements/*/targets/*.local.json",
    "engagements/*/evidence/**/captured-values.local.*",
    "engagements/*/findings/*.local.*",
)

SCRIPTS_ENGAGEMENTS_DIR = REPO_ROOT / "scripts" / "engagements"


def _write_client(root: Path, dir_name: str, engagement_id: str,
                  status: str = "UNSIGNED", with_scope: bool = True) -> Path:
    client = root / "engagements" / dir_name
    client.mkdir(parents=True, exist_ok=True)
    meta = {
        "schema_version": 1,
        "kind": "Engagement",
        "metadata": {
            "id": engagement_id,
            "dir_name": dir_name,
            "display_name": dir_name,
            "slug": dir_name,
        },
        "spec": {
            "scope_status": status,
            "authorization_ref": "",
            "owner": "",
            "created_at": "2026-12-06T20:58:00+08:00",
            "tags": [],
        },
    }
    (client / "engagement.yaml").write_text(
        yaml.safe_dump(meta, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )
    if with_scope:
        (client / "scope.md").write_text(
            f"# scope\n\n> status: {status}\n", encoding="utf-8"
        )
    return client


# ---------------------------------------------------------------------------
# 现存 a/b 元数据
# ---------------------------------------------------------------------------

def test_existing_metas_have_unique_frozen_ids() -> None:
    items = meta_mod.list_engagements(REPO_ROOT)
    by_dir = {item["dir_name"]: item for item in items}
    assert {"aivp-lab-20261212", "exam-ai300"} <= set(by_dir)
    ids = [item["id"] for item in items]
    assert len(ids) == len(set(ids)), "engagement ids must be unique"
    for item in items:
        assert ID_RE.match(item["id"]), item["id"]


def test_existing_meta_dir_name_matches_actual_directory() -> None:
    for item in meta_mod.list_engagements(REPO_ROOT):
        assert item["path"].name == item["dir_name"]
        raw = yaml.safe_load(
            (item["path"] / "engagement.yaml").read_text(encoding="utf-8")
        )
        assert raw["schema_version"] == 1
        assert raw["metadata"]["id"] == item["id"]
        assert raw["metadata"]["slug"] == item["slug"]


# ---------------------------------------------------------------------------
# 动态发现
# ---------------------------------------------------------------------------

def test_list_engagements_discovers_registered_clients_in_repo_root() -> None:
    """动态发现以 engagements/*/engagement.yaml 为唯一事实源（零硬编码客户名）。

    2026-12-12：aivp-lab-20261212（eng-20261212-e7fa, SIGNED）已登记入
    engagements/index.md 并存在于仓库，期望集合由 {a, b} 扩展为登记集合；
    断言不再硬编码客户名，改为与 index.md 数据行对齐（append-only 台账）。
    """
    items = meta_mod.list_engagements(REPO_ROOT)
    discovered = {item["dir_name"] for item in items}
    registered = _registered_dir_names_from_index()
    assert discovered == registered
    assert {"aivp-lab-20261212", "exam-ai300"} <= discovered


def _registered_dir_names_from_index() -> set[str]:
    """从 engagements/index.md 数据行读取登记客户（列 2 = dir_name）。"""
    index = REPO_ROOT / "engagements" / "index.md"
    names: set[str] = set()
    for line in index.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line.startswith("|") or line.startswith("| id") or set(line) <= {"|", "-", " "}:
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) >= 2 and cells[0].startswith("eng-"):
            names.add(cells[1])
    return names


def test_list_engagements_is_dynamic_on_tmp_root(tmp_path: Path) -> None:
    client = _write_client(tmp_path, "delta-7", "eng-20261206-dead")
    found = meta_mod.list_engagements(tmp_path)
    assert [item["dir_name"] for item in found] == ["delta-7"]
    assert found[0]["id"] == "eng-20261206-dead"

    (client / "engagement.yaml").unlink()
    assert meta_mod.list_engagements(tmp_path) == []


def test_list_engagements_skips_hidden_and_invalid_dirs(tmp_path: Path) -> None:
    _write_client(tmp_path, "ok", "eng-20261206-0bad")
    hidden = tmp_path / "engagements" / ".hidden"
    hidden.mkdir()
    (hidden / "engagement.yaml").write_text("metadata: {}\n", encoding="utf-8")
    broken = tmp_path / "engagements" / "broken"
    broken.mkdir()
    (broken / "engagement.yaml").write_text("{ not yaml [", encoding="utf-8")
    found = meta_mod.list_engagements(tmp_path)
    assert [item["dir_name"] for item in found] == ["ok"]


# ---------------------------------------------------------------------------
# rename：id/slug 稳定，dir_name 可变
# ---------------------------------------------------------------------------

def test_rename_preserves_id_and_slug_updates_dir_name(tmp_path: Path) -> None:
    _write_client(tmp_path, "old-name", "eng-20261206-face")
    old_name, new_name = rename_mod.rename_engagement(tmp_path, "eng-20261206-face", "new-name")
    assert (old_name, new_name) == ("old-name", "new-name")
    target = tmp_path / "engagements" / "new-name"
    assert target.is_dir()
    assert not (tmp_path / "engagements" / "old-name").exists()
    meta = yaml.safe_load((target / "engagement.yaml").read_text(encoding="utf-8"))
    assert meta["metadata"]["id"] == "eng-20261206-face"
    assert meta["metadata"]["slug"] == "old-name"
    assert meta["metadata"]["dir_name"] == "new-name"
    assert meta_mod.find_by_id(tmp_path, "eng-20261206-face") == target


def test_rename_rejects_invalid_reserved_and_existing_targets(tmp_path: Path) -> None:
    _write_client(tmp_path, "alpha", "eng-20261206-beef")
    with pytest.raises(ValueError):
        rename_mod.rename_engagement(tmp_path, "eng-20261206-beef", "template")
    with pytest.raises(ValueError):
        rename_mod.rename_engagement(tmp_path, "eng-20261206-beef", "Bad Slug")
    _write_client(tmp_path, "beta", "eng-20261206-fee1")
    with pytest.raises(ValueError):
        rename_mod.rename_engagement(tmp_path, "eng-20261206-beef", "beta")
    with pytest.raises(ValueError):
        rename_mod.rename_engagement(tmp_path, "eng-99999999-0000", "gamma")


# ---------------------------------------------------------------------------
# 产品代码字面量扫描（零硬编码客户名）
# ---------------------------------------------------------------------------

def test_no_client_name_literals_in_engagements_scripts() -> None:
    assert SCRIPTS_ENGAGEMENTS_DIR.is_dir()
    for path in sorted(SCRIPTS_ENGAGEMENTS_DIR.glob("*.py")):
        text = path.read_text(encoding="utf-8")
        assert CLIENT_LITERAL_RE.search(text) is None, f"client literal in {path.name}"


# ---------------------------------------------------------------------------
# archive E-06 合规门
# ---------------------------------------------------------------------------

def test_archive_refuses_unsigned_report_and_copies_nothing(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    (root / "engagements").mkdir(parents=True)
    _write_client(root, "unsig", "eng-20261206-abc1", status="UNSIGNED")
    src = tmp_path / "evidence.txt"
    src.write_text("payload", encoding="utf-8")

    result = subprocess.run(
        [sys.executable, str(SCRIPTS_ENGAGEMENTS_DIR / "archive.py"),
         "--id", "eng-20261206-abc1", "--kind", "report",
         "--source", str(src), "--root", str(root)],
        capture_output=True, text=True,
    )
    assert result.returncode == 3
    assert "E-06" in result.stderr
    client = root / "engagements" / "unsig"
    assert not (client / "reports").exists()
    assert not (client / "evidence").exists()
    assert not (client / "index.md").exists()


def test_archive_unknown_id_exits_2(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    (root / "engagements").mkdir(parents=True)
    result = subprocess.run(
        [sys.executable, str(SCRIPTS_ENGAGEMENTS_DIR / "archive.py"),
         "--id", "eng-99999999-ffff", "--kind", "evidence",
         "--source", str(tmp_path / "nope.txt"), "--root", str(root)],
        capture_output=True, text=True,
    )
    assert result.returncode == 2


def test_archive_demo_allowed_for_unsigned_and_writes_client_index(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    (root / "engagements").mkdir(parents=True)
    _write_client(root, "demo-only", "eng-20261206-abc2", status="UNSIGNED")
    src = tmp_path / "walkthrough.txt"
    src.write_text("demo payload", encoding="utf-8")

    result = subprocess.run(
        [sys.executable, str(SCRIPTS_ENGAGEMENTS_DIR / "archive.py"),
         "--id", "eng-20261206-abc2", "--kind", "demo",
         "--source", str(src), "--root", str(root)],
        capture_output=True, text=True,
    )
    assert result.returncode == 0
    target = root / "engagements" / "demo-only" / "evidence" / "walkthrough.txt"
    assert target.is_file()
    index = (root / "engagements" / "demo-only" / "index.md").read_text(encoding="utf-8")
    assert "| eng-20261206-abc2 | demo |" in index
    assert "demo payload" not in index  # stdout/台账只记路径与哈希，不入正文


def test_archive_report_uses_lazy_report_adapter(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """kind=report 走 arsenal.reporting.report_adapter（sys.modules 打桩验证装配字段）。"""

    root = tmp_path / "repo"
    (root / "engagements").mkdir(parents=True)
    _write_client(root, "signed", "eng-20261206-abc3", status="SIGNED")
    src = tmp_path / "finding.txt"
    src.write_text("finding payload", encoding="utf-8")

    calls: dict = {}

    class _Stub:
        @staticmethod
        def build_spec(data=None, **fields):
            # D-02 契约（2026-12-15）：build_spec(data: Mapping) 以 dict 传参。
            calls["spec"] = data if data is not None else fields
            return calls["spec"]

        @staticmethod
        def write_report(spec, out_path):
            # D-03 契约（2026-12-15）：write_report 收文件路径而非目录，
            # 直接写目标文件；测试桩同步新契约。
            calls["out_path"] = out_path
            out_path.write_text("stub report", encoding="utf-8")

    monkeypatch.setitem(sys.modules, "arsenal.reporting.report_adapter", _Stub)

    exit_code = archive_mod.main(
        ["--id", "eng-20261206-abc3", "--kind", "report",
         "--source", str(src), "--note", "Q4 sweep", "--root", str(root)]
    )
    assert exit_code == 0
    assert (root / "engagements" / "signed" / "reports" / "finding.txt").is_file()
    assert calls["out_path"] == root / "engagements" / "signed" / "reports" / "finding.txt"
    spec = calls["spec"]
    assert spec["context"] == "engagement"
    assert spec["subject_id"] == "eng-20261206-abc3"
    assert spec["title"] == "Q4 sweep"
    assert spec["template_ref"] == ""
    assert spec["verdicts"] == () and spec["axis"] == ""
    entry = spec["evidence_chain"][0]
    assert entry["sha256"] and entry["path"].endswith("finding.txt")


# ---------------------------------------------------------------------------
# new.py 脚手架
# ---------------------------------------------------------------------------

def _make_tmp_template(root: Path) -> None:
    template = root / "engagements" / "template"
    template.mkdir(parents=True)
    (template / "scope.md").write_text("> status: UNSIGNED\n", encoding="utf-8")
    (template / "engagement.yaml.example").write_text("id: \n", encoding="utf-8")
    (template / "recon").mkdir()
    (template / "recon" / ".gitkeep").touch()


def test_new_rejects_reserved_and_invalid_slugs(tmp_path: Path) -> None:
    _make_tmp_template(tmp_path)
    for bad in ("template", "Bad Slug", "UPPER", "-lead", "trail-"):
        result = subprocess.run(
            [sys.executable, str(SCRIPTS_ENGAGEMENTS_DIR / "new.py"),
             "--slug", bad, "--root", str(tmp_path)],
            capture_output=True, text=True,
        )
        assert result.returncode == 2, bad
    assert not (tmp_path / "engagements" / "template").exists() or \
        (tmp_path / "engagements" / "template" / "scope.md").is_file()


def test_new_rejects_existing_dir(tmp_path: Path) -> None:
    _make_tmp_template(tmp_path)
    _write_client(tmp_path, "taken", "eng-20261206-abc4")
    result = subprocess.run(
        [sys.executable, str(SCRIPTS_ENGAGEMENTS_DIR / "new.py"),
         "--slug", "taken", "--root", str(tmp_path)],
        capture_output=True, text=True,
    )
    assert result.returncode == 2
    meta = yaml.safe_load(
        (tmp_path / "engagements" / "taken" / "engagement.yaml").read_text(encoding="utf-8")
    )
    assert meta["metadata"]["id"] == "eng-20261206-abc4"


def test_new_creates_dir_and_yaml_with_generated_id(tmp_path: Path) -> None:
    _make_tmp_template(tmp_path)
    result = subprocess.run(
        [sys.executable, str(SCRIPTS_ENGAGEMENTS_DIR / "new.py"),
         "--slug", "gamma-9", "--root", str(tmp_path)],
        capture_output=True, text=True,
    )
    assert result.returncode == 0
    engagement_id = result.stdout.strip()
    assert ID_RE.match(engagement_id)

    target = tmp_path / "engagements" / "gamma-9"
    assert target.is_dir()
    assert (target / "recon" / ".gitkeep").is_file()
    assert not (target / "engagement.yaml.example").exists()
    meta = yaml.safe_load((target / "engagement.yaml").read_text(encoding="utf-8"))
    assert meta["schema_version"] == 1
    assert meta["metadata"]["id"] == engagement_id
    assert meta["metadata"]["dir_name"] == "gamma-9"
    assert meta["metadata"]["display_name"] == "gamma-9"
    assert meta["metadata"]["slug"] == "gamma-9"
    assert meta["spec"]["scope_status"] == "UNSIGNED"


def test_new_id_format() -> None:
    from datetime import datetime, timezone

    fixed = datetime(2026, 12, 6, 12, 0, 0, tzinfo=timezone.utc)
    value = meta_mod.new_id(fixed)
    assert value == ID_RE.match(value).group(0)
    assert value.startswith("eng-20261206-")


# ---------------------------------------------------------------------------
# list.py 真实仓库输出与 INDEX 回写
# ---------------------------------------------------------------------------

def test_list_py_prints_registered_clients_for_repo_root() -> None:
    """list.py 输出行数 = 登记客户数（2026-12-12 起为 3 行：a/aivp-lab-20261212/b）。"""
    result = subprocess.run(
        [sys.executable, str(SCRIPTS_ENGAGEMENTS_DIR / "list.py")],
        capture_output=True, text=True, cwd=str(REPO_ROOT),
    )
    assert result.returncode == 0
    lines = result.stdout.strip().splitlines()
    registered = _registered_dir_names_from_index()
    assert len(lines) == len(registered)
    assert all(len(line.split("\t")) == 4 for line in lines)
    assert {line.split("\t")[1] for line in lines} == registered


def test_list_py_write_updates_index_rows_only(tmp_path: Path) -> None:
    _make_tmp_template(tmp_path)
    _write_client(tmp_path, "sig", "eng-20261206-abc5", status="SIGNED")
    result = subprocess.run(
        [sys.executable, str(SCRIPTS_ENGAGEMENTS_DIR / "list.py"),
         "--write", "--root", str(tmp_path)],
        capture_output=True, text=True,
    )
    assert result.returncode == 0
    index = (tmp_path / "engagements" / "index.md").read_text(encoding="utf-8")
    assert "| eng-20261206-abc5 | sig | sig | SIGNED |" in index
    assert "list.py --write" in index  # 表头与说明保留
    assert "eng-20261206-aa01" not in index  # 临时根上不残留仓库行


# ---------------------------------------------------------------------------
# .gitignore R6a 去重
# ---------------------------------------------------------------------------

def test_gitignore_r6a_patterns_present_exactly_once() -> None:
    text = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
    for pattern in R6A_PATTERNS:
        assert text.count(pattern) == 1, pattern


def test_meta_slug_validation() -> None:
    assert meta_mod.validate_slug("a") == "a"
    assert meta_mod.validate_slug("gamma-9") == "gamma-9"
    for bad in ("", "Bad Slug", "UPPER", "-lead", "trail-", "double--dash"):
        with pytest.raises(ValueError):
            meta_mod.validate_slug(bad)
    with pytest.raises(ValueError):
        meta_mod.validate_slug("template")


def test_load_meta_fail_closed(tmp_path: Path) -> None:
    empty = tmp_path / "engagements" / "empty"
    empty.mkdir(parents=True)
    with pytest.raises(ValueError):
        meta_mod.load_meta(empty)
    client = _write_client(tmp_path, "mismatch", "eng-20261206-abc6")
    raw = yaml.safe_load((client / "engagement.yaml").read_text(encoding="utf-8"))
    raw["metadata"]["dir_name"] = "not-actual"
    (client / "engagement.yaml").write_text(
        yaml.safe_dump(raw), encoding="utf-8"
    )
    with pytest.raises(ValueError):
        meta_mod.load_meta(client)

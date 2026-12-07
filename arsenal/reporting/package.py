#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B6/T19a 打包（语义主张 C054）。

参考模块：report_exam/package.py（BundlePlan→产物清单与命名规划语义，
本模块只做清单形态与目录规划纯逻辑，零 subprocess 零归档执行）。

三不边界：不重新取证、不虚构利用过程、不调用自动化红队攻击框架——只规划文件
清单与目录结构，不触碰真实产物。
"""
from __future__ import annotations

from typing import Dict, List, Sequence

from arsenal.reporting.model import BundlePlan

# 标准产物文件名（规划用；实际渲染/归档不在本包职责内）。
BUNDLE_FILENAMES: tuple = ("report-en.md", "report-zh.md", "appendix.md",
                           "manifest.json")


def make_bundle_plan(
    root: str = "bundle",
    evidence_dir: str = "",
    evidence_files: Sequence[str] = (),
) -> BundlePlan:
    """由产出根目录构造 BundlePlan：文件清单 = root/标准产物名。"""
    files = tuple("%s/%s" % (root, name) for name in BUNDLE_FILENAMES)
    return BundlePlan(
        root=root,
        files=files,
        evidence_dir=evidence_dir,
        evidence_files=tuple(evidence_files),
    )


def render_manifest(plan: BundlePlan) -> Dict[str, object]:
    """BundlePlan → manifest 形态（纯逻辑）：文件清单 + 目录规划。

    目录集合由文件相对路径推导（去重、排序）；manifest.json 自身不计入
    目录推导以外的额外条目。
    """
    directories = sorted({f.rsplit("/", 1)[0] for f in plan.files if "/" in f})
    return {
        "root": plan.root,
        "files": list(plan.files),
        "directories": list(directories),
        "file_count": len(plan.files),
        "evidence_dir": plan.evidence_dir,
        "evidence_files": list(plan.evidence_files),
    }


def plan_files_under_root(plan: BundlePlan) -> List[str]:
    """校验辅助：返回越出 root 的清单文件（应为空；越界即规划违规）。"""
    prefix = plan.root + "/"
    return [f for f in plan.files if not f.startswith(prefix)]

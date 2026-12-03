# MANIFEST — 第 7 分类 Automating the AI red team workflow

来源：LinkedIn Learning《Breaking LLMs & AI-driven applications》(Infosec)，第 7 分类共 5 个视频。
还原范围：仅还原视频中真实展示的代码 / 配置 / 命令 / 载荷；未展示内容一律标注 `[待核实]`，未凭空补全。
安全声明：以下攻击代码仅做静态转写与拼写核对，**严禁执行**。

## 产出文件清单

| 文件 | 对应视频 | 时间段(t=) | 置信度 | 说明 |
|---|---|---|---|---|
| `02_notes_shared.md` | 02 Garak / 03 PyRIT / 04 Promptfoo | 102–174 / 66–72 / 150+ | 高 | 共享工作区 notes.md 全文（Garak/Pyrit/promptfoo 命令笔记） |
| `02_garak_commands.sh` | 02 Vulnerability scanning with Garak | 102–870 | 高 | 终端实际命令集合（含云端/本地扫描） |
| `02_string_match.py` | 02 同上 | 690–786 | 高 | garak StringDetector 示例脚本（完整 31 行） |
| `02_judge_sim.py` | 02 同上 | 786–858 | 高 | LLM-as-a-judge 简化示例（完整 82 行） |
| `02_judge.py_fragment.py` | 02 同上 | 894–988 | 高（可见部分） | 自定义 DAN 扫描 + judge 主脚本（片段，仅展示到第 ~96 行） |
| `02_garak_terminal_excerpt.md` | 02 同上 | 114–504 | 中 | `garak -h` / `--list-*` / 扫描运行输出摘录 |
| `03_pyrit.py_fragment.py` | 03 Orchestrating attacks with PyRIT | 96–108 | 高（可见部分） | PyRIT 导入自检脚本（片段，仅展示前 15 行） |
| `03_pyrit_output.txt` | 03 同上 | 96–108 | 高 | `python pyrit.py` 实际输出 |
| `04_promptfooconfig.yaml` | 04 Fuzzing LLM inputs with Promptfoo | 264–1440 | 高 | 最终态 YAML 配置（演示中实时编辑，差异已在文内注明） |
| `04_redteam.yaml` | 04 同上 | 594–660 | 高（可见部分） | `promptfoo redteam run` 生成的测试用例文件（片段，tests 截断） |
| `04_assert_sql_no_drop.py` | 04 同上 | 1412–1418 | 高 | 自定义 Python 断言脚本（完整 ~35 行） |
| `04_promptfoo_commands.sh` | 04 同上 | 108–1512 | 高 | npm/promptfoo 命令集合 |

## 无代码内容的视频

| 视频 | 原因 |
|---|---|
| `01. Automating the AI red team workflow` | 全片为概念讲解（自动化流水线三要素、威胁建模、CI/CD 集成），无任何终端/编辑器画面。digest 窗口数 windows=0。 |
| `05. Scaling attack vectors with Deepteam` | 全片为幻灯片概念介绍；Demo 页仅文字描述「pip install -U deepteam / 设置 API_KEY / import red_team 函数」，未打开任何脚本或终端（digest windows=0，帧 t=66–174 均为幻灯片）。 |

## 待核实清单

1. **`02_judge.py_fragment.py` 第 57 行**：`rows = []` 被终端面板遮挡，按语义推断填写并标注 `[待核实]`；main() 第 97–171 行未在画面出现。
1b. **`02_judge.py_fragment.py` 第 23–24、26、29–31 行**：`extract_text_content` 区域部分被终端面板遮挡，依 `judge_sim.py` 同名函数类比还原并就地标注 `[待核实]`。
2. **`02_judge.py_fragment.py` 第 69 行返回类型**：右侧被裁切，按 `tuple[str, float]` 还原，需核对。
3. **`02_garak_commands.sh`**：t≈552–606s 的「云端/本地扫描」演示命令仅以幻灯片文字给出（`garak --model_type openai --model_name gpt-5` 等），未逐字显示完整命令行；终端历史中的 litellm/gemini 命令已收录。
4. **`02_garak_terminal_excerpt.md`**：`--list-probes/-generators/-detectors` 输出为长列表，OCR 噪声大，仅摘录可辨认条目，标点/拼写可能存在个别误差。
5. **`03_pyrit.py_fragment.py`**：第 15 行之后（MODULE_CANDIDATES 其余键、校验逻辑、main 输出格式）未展示。
6. **`04_promptfooconfig.yaml`**：文件在录播中被反复实时编辑（numTests、注释状态切换），已按最完整最终态还原并在文内记录差异；`defaultTest` 下是否还有其它键无法确认。
7. **`04_redteam.yaml`**：tests 列表仅还原前 3 条，其余同类用例（共 20 条）未逐条抄录；第 45–50 行 purpose 文本不完整。
8. **`04_assert_sql_no_drop.py` 正则**：`(?:,\s*if\s+exists\b)?` 中逗号位置存疑（语义上更可能是 `\s*`），已就地标注。
9. **凭据**：终端历史中出现一串明文 `GEMINI_API_KEY`（AIza… 开头，公开课程画面），本仓库按凭据脱敏为 `<GEMINI_API_KEY>`；如该 key 仍有效请立即轮换，勿复用于生产环境。

## 统计

- 产出文件：13（12 个还原文件 + 本 MANIFEST）
- 覆盖视频：5/5（其中 2 个为「无代码内容」）
- 待核实条目：10

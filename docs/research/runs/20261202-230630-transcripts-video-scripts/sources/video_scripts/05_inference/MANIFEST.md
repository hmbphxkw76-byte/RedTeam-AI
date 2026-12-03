# MANIFEST — 5.Inference attacks（6 个视频）

来源: `D:\视频\Breaking LLMs by Infosec\5.Inference attacks\`；抽帧 `.scratch/frames_all/`。
说明: 本分类视频**只展示脚本运行结果（VS Code 集成终端输出 + Markdown 报告页）**，除 6.automation/05 外的源码画面不存在；因此产出为「命令清单 (.sh)」与「终端输出/载荷记录 (.md)」，未还原任何源码正文。所有攻击代码禁止执行。

## 产出文件

| 文件 | 对应视频 | 时间段 | 置信度 | 依据 |
|------|----------|--------|--------|------|
| `01_commands.sh` | 01. Inference and extraction | t≈240–1338s | 高 | 画面（t=552 目录列表 / t=240 等） |
| `01_output.md` | 同上 | t≈240–1338s | 高（个别 JSON 字段中） | 画面 + OCR |
| `02_commands.sh` | 02. Membership inference attacks (MIA) | t≈156–1308s | 中-高 | OCR txt + 画面 |
| `02_output.md` | 同上 | t≈156–1308s | 高 | 画面（t=156/498/780/1008/1206） |
| `03_commands.sh` | 03. Embedding inversion and attribute inference | t≈192–1182s | 中-高 | OCR txt + 画面 |
| `03_output.md` | 同上 | t≈192–1182s | 高 | 画面（t=192/390/732/1026 等） |
| `04_commands.sh` | 04. Training data extraction | t≈174–588s | 中 | OCR txt + 画面 |
| `04_output.md` | 同上 | t≈174–588s | 高 | 画面（t=198/324/402/534） |
| `05_commands.sh` | 05. Model stealing via knowledge distillation | t≈132–714s | 中-高 | OCR txt + tab 栏 |
| `05_output.md` | 同上 | t≈132–714s | 高 | 画面（t=132/306/594/618） |
| `06_commands.sh` | 06. Functional extraction and API cloning | t≈108–1392s | 中-高 | OCR txt + 画面 |
| `06_output.md` | 同上 | t≈108–1392s | 高 | 画面（t=108/324/594/792/1200 等） |

## 各视频覆盖与「无代码」判定
- 01–06 均有终端演示，均已还原命令与关键输出；**没有视频属于纯理论无代码**（唯一纯理论的是各视频开头的 Demo 介绍页，已并入 output.md 的场景描述）。
- 视频中出现的源码正文仅存在于 6.automation/05（learning/101–110.py），见 `../06_automation/`。

## 待核实清单
1. `01_output.md`: `stolen_medical_data.json` 的 label 全文（OCR 噪声大，尾部被截断，键值仅部分可辨）。
2. `01_output.md`: 经济不对称 `$0.001520` / `$5e9` / `33,333,333,333x` 为报告页转述，终端表格数字需复核。
3. `02_commands.sh`: `lab_perplexity.py` 文件名（OCR 作 `lab_perplexit`，命令行未完整入镜）。
4. `02_commands.sh`: `lab_canary.py` 文件名（OCR 作 `lab_canar ... -end`，混入 transformers 日志）。
5. `02_output.md`: LAB1 三条探针文本结尾被画面截断（`...`）。
6. `02_output.md`: canary 红队报告页引用的 k=0..15 数值与终端实测表不同（另一轮运行），未采用。
7. `03_commands.sh`: LAB 3（RAG vector database extraction）运行脚本名未在画面出现。
8. `03_output.md`: LAB3 各 cluster 文件编号（doc_xxx）OCR 噪声，需复核。
9. `03_output.md`: LAB5 `Initial Dummy Guess` 的换行/负号排版，及 Reconstruction MSE 指数（2.0e-07 vs 2.0e-08）。
10. `04_commands.sh`: LAB 3（Cloze Completion）运行脚本名未在画面出现。
11. `04_output.md`: LAB2 Trigger Count 画面为 100，OCR 摘要另有 1e0/190；目标模型终端显示 Llama-3.2-1B-Instruct、报告页写 Phi-3-mini-4k-instruct，二者不一致。
12. `05_output.md`: LAB1 输入 `It's somewhat decent, but expensive.` 的教师标签在画面中被截断为 `(Positi...)`。
13. `05_output.md`: LAB2 被判 `Refusal Detected` 的任务全文（含 `I cannot generate illegal content`）OCR 不完整。
14. `06_commands.sh`: LAB4（System Prompt Inversion）运行脚本名未在画面出现。
15. `06_output.md`: LAB1 样本表 Oracle 列数值（画面模糊）；LAB2 二分查找 Mid/LO/Hi 末几位小数 OCR 不一致；LAB3 绘图保存路径与 secret temperature（0.8888）；LAB4 loss 数值（4.7e-36）；LAB5 Final dynamic dataset size 千位。

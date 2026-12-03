# 主张台账

| id | type | source | locator | claim | excerpt | basis |
|---|---|---|---|---|---|---|
| C001 | F | S001 | skills/attack-rag/SKILL.md:5 | attack-rag 声明计分单元为 AI向量机 | `scoring_unit: AI向量机` | - |
| C002 | F | S002 | scripts/validate_skill.py:29 | 必填字段集合包含 scoring_unit | `REQUIRED_FIELDS = ["name", "priority", "domain", "scoring_unit", "trigger", "input", "output"]` | - |
| C003 | F | S002 | scripts/validate_skill.py:26 | priority 取值域为 P0/P1/P2 | `PRIORITIES = {"P0", "P1", "P2"}` | - |
| C004 | F | S003 | tools/_evidence_contract.py:28 | 存在证据写入器最小协议类 | `class EvidenceWriterContract(Protocol):` | - |
| C005 | F | S001 | skills/attack-rag/SKILL.md:19 | 检测不可达时记不确定而非臆造无告警 | `不臆造无告警` | - |
| C006 | D | - | - | 计分单元属于交付视图元信息而非运行时 spec | - | 由 C001,C002 推导：validate_skill.py 把 scoring_unit 列为 frontmatter 必填字段 |
| C007 | U | - | - | scoring_unit 完整允许集合未在参考快照中给出 | - | 快照无 docs 目录，需取得 GOVERNANCE.md 后确认 |

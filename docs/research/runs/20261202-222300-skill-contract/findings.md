# 研究发现

## 结论

attack-rag 在 frontmatter 中声明计分单元为 AI向量机 [C001]。校验器把 scoring_unit 列入必填字段集合 [C002]，且 priority 使用封闭取值域 P0/P1/P2 [C003]。证据侧存在最小写入协议类 EvidenceWriterContract [C004]。检测不可达时要求记录不确定、不臆造无告警 [C005]。由上述字段位置可推导：计分单元属于交付视图元信息而非运行时 spec [C006]。

## 待确认

scoring_unit 的完整允许集合未在参考快照中给出，需取得 GOVERNANCE.md 后确认 [C007]。

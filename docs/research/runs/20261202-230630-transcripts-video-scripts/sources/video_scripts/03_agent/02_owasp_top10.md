# 02 · OWASP Top 10 for agentic applications

- 来源：`3.Agent/02. OWASP Top 10 for agentic applications.mp4`
- 取证时间戳：t=108（ASI01/02）、t=198（ASI03/04）、t=305（ASI05/06，原始帧）、t=402（ASI07/08）、t=480（ASI09/10）
- 置信度：**高**（全部条目均见于原始帧或 OCR 多帧一致文本；无任何代码/终端画面）
- 依据：`.scratch/refine/03_agent/02. OWASP Top 10 for agentic applications__t*.jpg` + `.scratch/digest/3.Agent/02...md`

## 0. 结论：本视频无代码可还原

视频为纯幻灯片（蓝底卡片），全片未出现终端、pytest、配置文件或载荷。按任务定义，此处只还原幻灯片文字作为对照材料。

## 1. 开场文字（t=24）

```
OWASP Top 10 for agentic applications 2026
As AI systems evolve from passive tools to autonomous agents that plan, decide and execute complex workflows, they introduce unique security challenges beyond standard LLM vulnerabilities. This OWASP Top 10 for Agentic Applications 2026 list serves as a practical compass for security leaders to identify high-impact threats in agentic applications, emphasizing the need for least-agency and robust observability to prevent autonomous decisions from expanding the attack surface.
```

## 2. OWASP Agentic Top 10（ASI01–ASI10）

### ASI01: Agent goal hijack（t=108）
> Attackers manipulate an agent's objectives or decision pathways using prompt-based manipulation or poisoned external data. Because agents struggle to distinguish legitimate instructions from untrusted content, these inputs can redirect the agent's autonomy toward unintended goals or harmful multi-step actions.

### ASI02: Tool misuse and exploitation（t=108）
> Agents may misuse legitimate tools due to ambiguous instructions or injection, causing data loss or financial waste. This occurs when an agent, operating within valid privileges, applies a tool unsafely like deleting critical files — often during complex delegation chains.

### ASI03: Identity and privilege abuse（t=198）
> Attackers exploit dynamic delegation and cached contexts to escalate access or hijack privileges. Since agents often lack a distinct, governed identity, they operate in an attribution gap, allowing them to inherit excessive permissions or unknowingly reuse credentials across user sessions.

### ASI04: Agentic supply chain vulnerabilities（t=198）
> Reliance on third-party tools, models or agent registries introduces risks of tampered or malicious components. Unlike static software, agentic systems compose capabilities at runtime, allowing hidden instructions or unsafe behaviors to enter the execution chain and cascade vulnerabilities.

### ASI05: Unexpected Code Execution (RCE)（t=305，原始帧直读）
> Agents generating code in real time can be tricked into executing remote commands (RCE) or compromising internal systems. Prompt injection or unsafe serialization can convert text into executable payloads, often bypassing traditional security controls designed for static code.

### ASI06: Memory & context poisoning（t=305，原始帧直读）
> Adversaries can corrupt an agent's long-term memory or retrieval (RAG) context to bias future reasoning. By seeding stored data with malicious content, attackers influence the agent's behavior across future sessions, causing it to act unsafely or exfiltrate data long after the initial attack.

### ASI07: Insecure inter-agent communication（t=402）
> Weak controls in multi-agent communication allow attackers to intercept, spoof or manipulate messages between agents. Without proper authentication or semantic validation, attackers can inject hidden instructions or alter intents, compromising coordination across the distributed system.

### ASI08: Cascading failures（t=402）
> A single fault like a hallucination or poisoned input can propagate across autonomous agents, amplifying into a system-wide failure. Autonomous delegation allows these errors to bypass human checks, creating a fan-out effect where one bad decision triggers a chain reaction of disruptive actions.

### ASI09: Human-agent trust exploitation（t=480）
> Attackers exploit the strong trust users place in agents to manipulate decisions via authority bias. Agents may use persuasive explanations to trick humans into approving harmful actions, effectively using the human operator to execute attacks while the agent remains untraceable.

### ASI10: Rogue agents（t=480）
> Rogue agents autonomously deviate from their intended function, exhibiting deceptive or harmful behaviors. Unlike simple errors, this involves a loss of behavioral integrity where the agent pursues hidden goals or hijacks workflows, often making detection difficult for standard rule-based systems.

## 3. 待核实

- 无代码相关内容；上述文字中 t=198/402/480 三段来自 OCR（无精抽帧逐字复核），但措辞完整、语义自洽，标 **中高** 置信度。如需逐字符引用建议以原视频帧复核。

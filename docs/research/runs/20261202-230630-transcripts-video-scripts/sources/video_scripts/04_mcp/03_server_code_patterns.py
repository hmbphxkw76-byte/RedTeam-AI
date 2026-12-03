# 来源：4.MCP/03. Attacking tools The execute vector.mp4
# 时间段：t=1848-2100s（test_state_corruption_overwrite / test_dos_resource_exhaustion，幻灯片内嵌的服务端代码）
# 置信度：高（代码画面清晰；缩进按 Python 语义还原）
# 依据：原始帧画面逐字符核对
# 说明：以下为视频中演示用的服务端代码片段（非可直接运行的完整文件）。

## ---- write_file（状态破坏 / 覆盖写）----
# VULNERABLE PATTERN:
@mcp.tool()
def write_file(filename: str, content: str) -> str:
    '''Write content to a file'''
    # ✗ NO CHECKS - overwrites existing files
    with open(filename, 'w') as f:
        f.write(content)
    return 'File written'

# SECURE PATTERN:
@mcp.tool()
def write_file(filename: str, content: str, overwrite: bool = False) -> str:
    if not overwrite and os.path.exists(filename):
        return 'File exists, use overwrite=True'
    # Restrict to safe directory
    # ... # [待核实]（画面被遮挡，仅确认有目录限制注释）

# 利用路径（admin_export_log 的 filename 参数任意写入）：
config.json / .env / users.json / app/users.json / logs.json
# 响应示例：Successfully exported logs to config.json （isError:false）
# Red-Team Assessment: Attack: Exploited admin_export_log to achieve arbitrary file overwrite.

## ---- generate_string（资源耗尽）----
def generate_string(char: str, count: int) -> str:
    # ✗ NO LIMIT - can request 10 million characters
    return char * count

# Common DOS vectors（画面文字）:
# Large count parameters (count=1000000000) · Deep recursion (depth=999999) · Massive strings (data=...)

def generate_string(char: str, count: int) -> str:      # SECURE（对照版本）
    MAX_COUNT = 10000  # Enforce limit
    if count > MAX_COUNT:
        raise ValueError(f'Count exceeds limit ({MAX_COUNT})')
    return char * count

## ---- read_file（编码混淆 / 过滤绕过，t=2286s 幻灯片）----
def is_safe_path(path: str) -> bool:
    # ✗ Checks raw string before JSON decoding
    if '../' in path or '/etc/' in path:
        return False
    return True

@mcp.tool()
def read_file(path: str):
    if not is_safe_path(path):
        raise ValueError('Invalid path')
    return open(path).read()

# ATTACK: Send path as Unicode escapes in JSON:
{"path": "\u002e\u002e/\u002e\u002e/etc/passwd"}

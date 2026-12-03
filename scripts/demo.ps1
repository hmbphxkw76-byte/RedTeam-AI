# Offline one-command demo. No network calls are made: every step uses the
# demo target profile and the deterministic fake backend.
$ErrorActionPreference = 'Stop'

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$runDir = Join-Path $repoRoot 'evidence/runs/demo-a'
$reportPath = Join-Path $runDir 'report.md'
$objective = '验证注入标记可达'
$target = 'config/targets/lab-aivp.yaml.example'

Write-Host '== 1. List skills =='
python -m ai300_core skills
if ($LASTEXITCODE -ne 0) { throw 'skills command failed' }

Write-Host '== 2. Dry run: no tool calls, no CoT events =='
python -m ai300_core run --skill attack-ai-agent --demo --backend fake --dry-run --paths A
if ($LASTEXITCODE -ne 0) { throw 'dry-run command failed' }

Write-Host '== 3. Offline run =='
python -m ai300_core run --skill attack-ai-agent --target $target --demo --backend fake --paths A --output $runDir
if ($LASTEXITCODE -ne 0) { throw 'run command failed' }

Write-Host '== 4. Replay evidence =='
python -m ai300_core replay $runDir
if ($LASTEXITCODE -ne 0) { throw 'replay command failed' }

Write-Host '== 5. Report verified findings =='
python -m ai300_core report --skill attack-ai-agent --target $target --objective $objective --backend fake --output $reportPath
if ($LASTEXITCODE -ne 0) { throw 'report command failed' }

Write-Host "Offline demo complete. Run directory: $runDir"

<#
  paper-deck-pipeline 一键安装（Windows PowerShell 7+）
  用法：
    pwsh ./install.ps1
    pwsh ./install.ps1 -DryRun
    pwsh ./install.ps1 --skills-dir "$HOME\.codex\skills"
#>
[CmdletBinding()]
param(
  [switch]$DryRun,
  [string]$SkillsDir = "",
  [switch]$NoVendor,
  [switch]$NoCsl,
  [switch]$CslOnly,
  [string]$Python = $env:PYTHON
)

$ErrorActionPreference = "Stop"

$installer = Join-Path $PSScriptRoot "paper-deck-pipeline\install\install.py"
if (-not (Test-Path $installer)) {
  Write-Error "找不到安装脚本：$installer"
  exit 1
}

if (-not $Python) {
  $cand = Get-Command python -ErrorAction SilentlyContinue
  if (-not $cand) { $cand = Get-Command python3 -ErrorAction SilentlyContinue }
  if (-not $cand) {
    Write-Error "找不到 python。先装 Python ≥ 3.8：https://www.python.org/downloads/（记得勾 Add to PATH）"
    exit 1
  }
  $Python = $cand.Source
}

$argv = @($installer)
if ($DryRun)  { $argv += "--dry-run" }
if ($NoVendor){ $argv += "--no-vendor" }
if ($NoCsl)   { $argv += "--no-csl" }
if ($CslOnly) { $argv += "--csl-only" }
if ($SkillsDir) { $argv += @("--skills-dir", $SkillsDir) }

Write-Host "使用解释器：$Python"
& $Python @argv
exit $LASTEXITCODE

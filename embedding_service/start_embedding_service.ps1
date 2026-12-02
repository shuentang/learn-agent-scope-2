$ErrorActionPreference = "Stop"

$serviceRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$condaExe = if ($env:CONDA_EXE) { $env:CONDA_EXE } else { "C:\ProgramData\miniconda3\Scripts\conda.exe" }

if (-not (Test-Path -LiteralPath $condaExe)) {
    throw "找不到 Conda：$condaExe。请设置 CONDA_EXE，或修改脚本中的 conda 路径。"
}

if (-not (Test-Path -LiteralPath "D:\model\bge-m3")) {
    throw "找不到模型目录：D:\model\bge-m3"
}

Set-Location -LiteralPath $serviceRoot
$env:MODEL_PATH = "D:\model\bge-m3"
$env:MODEL_NAME = "bge-m3"
$env:MODEL_DEVICE = "cuda"
$env:USE_FP16 = "true"
$env:MODEL_MAX_LENGTH = "512"
$env:MAX_BATCH_SIZE = "64"

Write-Host "启动本地 BGE-M3 Embedding 服务..." -ForegroundColor Cyan
Write-Host "模型：$env:MODEL_PATH"
Write-Host "设备：$env:MODEL_DEVICE，FP16：$env:USE_FP16"
Write-Host "接口：http://127.0.0.1:8000/v1/embeddings"
Write-Host "Swagger：http://127.0.0.1:8000/docs"
Write-Host "按 Ctrl+C 停止服务。" -ForegroundColor Yellow

& $condaExe run --no-capture-output -n embedding uvicorn app.main:app --host 0.0.0.0 --port 8000
if ($LASTEXITCODE -ne 0) {
    throw "Embedding 服务退出，退出码：$LASTEXITCODE"
}

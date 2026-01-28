# stop_app.ps1
# Script to shut down Gemma-Flow Translator and Ollama services

Write-Host "--- Shutting down Gemma-Flow Translator ---" -ForegroundColor Cyan

# 1. Kill GemmaFlow Executable
$gemmaProc = Get-Process -Name "GemmaFlow" -ErrorAction SilentlyContinue
if ($gemmaProc) {
    Write-Host "Stopping GemmaFlow.exe..."
    Stop-Process -Name "GemmaFlow" -Force
}

# 2. Kill Python instances running main.py (be careful not to kill other python stuff, though usually safe here)
# We can filter by Command Line if needed, but simple Kill is often what users want for a "Reset"
$pythonProcs = Get-CimInstance Win32_Process -Filter "name = 'python.exe' AND CommandLine LIKE '%main.py%'"
foreach ($p in $pythonProcs) {
    Write-Host "Stopping Python background process (ID: $($p.ProcessId))..."
    Stop-Process -Id $p.ProcessId -Force
}

# 3. Stop Ollama
$ollamaProc = Get-Process -Name "ollama" -ErrorAction SilentlyContinue
if ($ollamaProc) {
    Write-Host "Stopping Ollama engine..."
    Stop-Process -Name "ollama" -Force
}

Write-Host "All processes stopped successfully." -ForegroundColor Green

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot

$targetExe = Join-Path $root ".venv\Scripts\pythonw.exe"
$argument = Join-Path $root "main.py"
$icon = Join-Path $root "assistant\gui\assets\icon.ico"

$wshell = New-Object -ComObject WScript.Shell

function New-NovaShortcut($path) {
    $shortcut = $wshell.CreateShortcut($path)
    $shortcut.TargetPath = $targetExe
    $shortcut.Arguments = "`"$argument`""
    $shortcut.WorkingDirectory = $root
    if (Test-Path $icon) {
        $shortcut.IconLocation = $icon
    }
    $shortcut.Description = "Launch Nova, your local AI assistant"
    $shortcut.Save()
}

$desktopPath = Join-Path ([Environment]::GetFolderPath("Desktop")) "Nova.lnk"
New-NovaShortcut $desktopPath
Write-Host "Desktop shortcut: $desktopPath"

$startupPath = Join-Path ([Environment]::GetFolderPath("Startup")) "Nova.lnk"
New-NovaShortcut $startupPath
Write-Host "Startup shortcut (auto-launch on login): $startupPath"

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Split-Path -Parent $PSScriptRoot)).Path
$python = (Resolve-Path -LiteralPath (Join-Path $root '.venv\Scripts\pythonw.exe')).Path
$name = 'BLG625-Study-Backup'
$user = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$action = New-ScheduledTaskAction -Execute $python -Argument '-B -X utf8 src\backup.py' -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Daily -At '19:00'
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 15) -ExecutionTimeLimit (New-TimeSpan -Minutes 5) -MultipleInstances IgnoreNew
$old = Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
if ($old) {
    if ($old.Actions.Execute -ne $python -or $old.Actions.Arguments -ne $action.Arguments) {
        throw 'Task name already in use'
    }
} else {
    Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description 'BLG625 local SQLite and online D1 response archive' | Out-Null
}
Start-ScheduledTask -TaskName $name
Start-Sleep -Seconds 2
Get-ScheduledTaskInfo -TaskName $name | Select-Object LastRunTime,LastTaskResult,NextRunTime

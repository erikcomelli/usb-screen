@echo off
rem Para o servidor do editor.
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { ($_.Name -eq 'USBScreen.exe' -or $_.Name -eq 'pythonw.exe') -and $_.CommandLine -like '* editor*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"

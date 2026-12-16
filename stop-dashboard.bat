@echo off
rem Para a USB Screen (dashboard).
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { ($_.Name -eq 'USBScreen.exe' -or $_.Name -eq 'pythonw.exe') -and $_.CommandLine -like '*dashboard*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"

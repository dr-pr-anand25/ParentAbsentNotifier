@echo off
cd /d "E:\GITHUB\ParentAbsentNotifier"

REM 1. Clean up temp dumps and close locked Excel
if exist "call_ui.xml" del /f /q "call_ui.xml"
taskkill /f /im EXCEL.EXE >nul 2>&1

REM 2. Start ADB and instantly connect using discovered mDNS IP:PORT
.\platform-tools\adb.exe start-server >nul 2>&1
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$adb = '.\platform-tools\adb.exe';" ^
  "if ((& $adb devices) -match '\tdevice') { exit 0 };" ^
  "$mdns = & $adb mdns services | Select-String '_adb-tls-connect\._tcp\s+(\d+\.\d+\.\d+\.\d+:\d+)';" ^
  "if ($mdns) {" ^
  "  $endpoint = $mdns.Matches[0].Groups[1].Value;" ^
  "  Write-Host \"[ADB] Found Redmi 9 Prime via mDNS at $endpoint - connecting...\";" ^
  "  & $adb connect $endpoint | Out-Null;" ^
  "};" ^
  "if ((& $adb devices) -match '\tdevice') { exit 0 } else { exit 1 }"

if %errorlevel% equ 0 goto launch

REM 3. Only shown if phone Wi-Fi or Wireless Debugging is OFF
echo.
echo ============================================================================
echo [ERROR] Could not detect your Redmi 9 Prime via mDNS!
echo.
echo Please check:
echo  1. Your phone and your laptop are connected to the same Wi-Fi network.
echo  2. On your Redmi 9 Prime, open:
echo     Settings -^> Additional settings -^> Developer options
echo     and keep "Wireless debugging" toggled ON.
echo ============================================================================
echo.
pause

:launch
start "" pythonw.exe absentee_caller_app.py

@echo off
chcp 65001 >nul
title Mousike - tao loi tat

rem Tao loi tat ra Desktop va Start Menu, tro toi Mousike.exe NAM CUNG THU MUC
rem voi file nay. Khong go cung duong dan: thu muc nay chuyen di dau cung chay,
rem va go cung thi loi tat chet ngay khi ban chuyen no.

set "GOC=%~dp0"
set "EXE=%GOC%Mousike.exe"

if not exist "%EXE%" (
    echo Khong tim thay Mousike.exe canh file nay.
    echo Hay de "Tao loi tat.bat" trong cung thu muc voi Mousike.exe.
    pause
    exit /b 1
)

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$w = New-Object -ComObject WScript.Shell;" ^
  "$dich = @([Environment]::GetFolderPath('Desktop'), (Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs'));" ^
  "foreach ($d in $dich) {" ^
  "  $lnk = $w.CreateShortcut((Join-Path $d 'Mousike.lnk'));" ^
  "  $lnk.TargetPath = '%EXE%';" ^
  "  $lnk.WorkingDirectory = '%GOC%';" ^
  "  $lnk.IconLocation = '%EXE%,0';" ^
  "  $lnk.Description = 'Mousike - trinh phat nhac offline';" ^
  "  $lnk.Save();" ^
  "  Write-Host ('Da tao: ' + (Join-Path $d 'Mousike.lnk'))" ^
  "}"

echo.
echo Xong. Go "mousike" o Start de mo, hoac bam loi tat ngoai man hinh nen.
pause

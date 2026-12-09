@echo off
rem Cai dat mot lan sau khi clone: tim OMNeT++ 6.5.0, tai INET 4.7.0 da build san vao deps\
setlocal
cd /d "%~dp0"
call CSMA_CA_Education\chay_kich_ban\_opp.cmd || goto :fail
echo OMNeT++: %OPP%
if exist deps\inet-4.7.0\src\libINET.dll (echo INET 4.7.0 da co trong deps\. & goto :ok)
set "URL=https://github.com/ChenChuyn/et4230-csma-ca-omnetpp/releases/download/inet-4.7.0-win64/inet-4.7.0-win64-omnetpp6.5.zip"
echo Dang tai INET 4.7.0 da build san (~30 MB), giai nen vao deps\ ...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; New-Item -ItemType Directory -Force deps | Out-Null; Invoke-WebRequest -Uri '%URL%' -OutFile deps\inet.zip; Expand-Archive -Force deps\inet.zip deps; Remove-Item deps\inet.zip"
if not exist deps\inet-4.7.0\src\libINET.dll goto :fail
:ok
echo.
echo Xong. Nhap dup cac file trong CSMA_CA_Education\chay_kich_ban\ de chay tung kich ban.
pause
exit /b 0
:fail
echo.
echo [LOI] Cai dat chua xong. Xem muc "Cai dat" trong README.md (co cach build INET tu ma nguon).
pause
exit /b 1

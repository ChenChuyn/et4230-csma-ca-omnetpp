@echo off
rem Tim thu muc OMNeT++ 6.5 -> bien OPP. Thu: bien OMNETPP_ROOT, roi cac vi tri cai thuong gap.
set "OPP="
if defined OMNETPP_ROOT if exist "%OMNETPP_ROOT%\tools\win32.x86_64\usr\bin\bash.exe" set "OPP=%OMNETPP_ROOT%"
if not defined OPP for %%D in ("C:\omnetpp" "C:\omnetpp-6.5.0" "D:\omnetpp" "D:\omnetpp-6.5.0" "%USERPROFILE%\omnetpp-6.5.0" "%USERPROFILE%\omnetpp") do if not defined OPP if exist "%%~D\tools\win32.x86_64\usr\bin\bash.exe" set "OPP=%%~D"
if defined OPP exit /b 0
echo [LOI] Khong tim thay OMNeT++ 6.5.0. Cai vao C:\omnetpp, hoac dat bien moi truong OMNETPP_ROOT tro toi thu muc cai.
exit /b 1

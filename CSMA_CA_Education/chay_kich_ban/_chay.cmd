@echo off
rem Chạy một kịch bản trong Qtenv. Dùng: _chay.cmd <Config> <run>   (các file Sxx_*.cmd gọi file này)
rem OMNeT++ cài ở C:\omnetpp; nếu khác, đổi dòng dưới.
set "OPP=C:\omnetpp"
set "ROOT=%~dp0.."
set "HOME=%OPP%"
set "MSYSTEM=CLANG64"
set "CHERE_INVOKING=1"
"%OPP%\tools\win32.x86_64\usr\bin\bash.exe" -lc "cd \"$(cygpath -u \"$OPP\")\" && . ./setenv -q >/dev/null 2>&1; cd \"$(cygpath -u \"$ROOT\")\" && sh run.sh Qtenv %1 -r %2"
if errorlevel 1 pause

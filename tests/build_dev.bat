@echo off
rem Builds the G4HoodieDev test harness DLL into G4Hoodie\build\tests\G4HoodieDev.
setlocal
set ROOT=%~dp0..\
set OUT=%ROOT%build
set SDK=%ROOT%..\ModLoader\include
if not exist "%OUT%\obj" mkdir "%OUT%\obj"
if not exist "%OUT%\tests\G4HoodieDev" mkdir "%OUT%\tests\G4HoodieDev"
where cl >nul 2>nul || call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 1
pushd "%ROOT%"
cl /nologo /std:c++20 /O2 /MT /EHsc /W3 /Zi /DUNICODE /D_UNICODE /I"%SDK%" /LD /Fo"%OUT%\obj\\" /Fd"%OUT%\obj\\" "%ROOT%tests\G4HoodieDev\G4HoodieDev.cpp" /Fe"%OUT%\tests\G4HoodieDev\G4HoodieDev.dll" /link /DEBUG /INCREMENTAL:NO
set ERR=%ERRORLEVEL%
popd
exit /b %ERR%

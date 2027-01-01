@echo off
rem Puts every menu change in, one after the other, in the order that works.
rem To leave one out, put rem in front of its line. The first time, it keeps your
rem untouched menu file as code.pbin.original, and it starts from that one every
rem time, so it can be run again after a change. Use a file that no other tool has
rem changed.
setlocal
rem Close the game first. Run it as it is, or with your game folder after it:
rem   "%~nx0" "D:\Games\My Game"
set "GAME=%~1"
if "%GAME%"=="" set "GAME=C:\CSGO Project"
set "PBIN=%GAME%\csgo\panorama\code.pbin"
if not exist "%PBIN%" (
  echo Could not find %PBIN%
  echo Drag your game folder onto this file, or change the GAME line in it.
  pause
  exit /b 1
)
rem cs-game-tools.exe is the same tools with Python built in, for a PC without
rem Python. Without it, Python itself is used.
set TOOL="%~dp0cs-game-tools.exe"
if not exist %TOOL% set TOOL=py -3 "%~dp0cs_game_tools.py"
if not exist "%PBIN%.original" copy /y "%PBIN%" "%PBIN%.original" >nul
copy /y "%PBIN%.original" "%PBIN%" >nul
%TOOL% floats "%PBIN%" || goto stopped
%TOOL% stickers "%PBIN%" || goto stopped
%TOOL% killfeed "%PBIN%" || goto stopped
%TOOL% stats "%PBIN%" || goto stopped
%TOOL% duel "%PBIN%" || goto stopped
%TOOL% ranks "%PBIN%" || goto stopped
%TOOL% menu "%PBIN%" || goto stopped
%TOOL% console "%PBIN%" || goto stopped
%TOOL% news "%PBIN%" || goto stopped
%TOOL% operation "%PBIN%" || goto stopped
%TOOL% replay "%PBIN%" || goto stopped
%TOOL% radar "%PBIN%" || goto stopped
%TOOL% watch "%PBIN%" || goto stopped
%TOOL% play "%PBIN%" || goto stopped
%TOOL% watermark "%GAME%" || goto stopped
%TOOL% language "%GAME%" || goto stopped
echo.
echo Everything is in.
pause
exit /b 0
:stopped
echo.
echo It stopped at the step above. The lines above say why.
pause
exit /b 1

@echo off
rem Our ratings, tiers and levels on the scoreboard, player card, end of match and
rem lobby. The words for them are in Apply-Case-Watch-Language-To-Game.bat.
rem Safe to run more than once. The files from before are kept beside the new
rem ones, or in the .dev\backups folder of the game when that is there.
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
%TOOL% ranks "%PBIN%"
if errorlevel 1 echo It did not finish. The lines above say why.
echo.
pause

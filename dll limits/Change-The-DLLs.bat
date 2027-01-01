@echo off
rem Puts our few changes into the game's own DLLs: a changed menu file may load,
rem and the gun in your hands can be moved further. It checks your files first
rem and keeps the game's own ones with .original at the end of the name.
setlocal
rem Close the game first. Run it as it is, or with your game folder after it:
rem   "%~nx0" "D:\Games\My Game"
rem To put the game's own bytes back: add --undo after the folder.
set "GAME=%~1"
if "%GAME%"=="" set "GAME=C:\CSGO Project"
py -3 "%~dp0dll_changes.py" "%GAME%" %2
if errorlevel 1 echo Not everything was changed. The lines above say why.
echo.
pause

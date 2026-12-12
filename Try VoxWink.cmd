@echo off
setlocal DisableDelayedExpansion
set "VW_BLEND="
set "VW_APP="
if defined VOXWINK_BLENDER if exist "%VOXWINK_BLENDER%" set "VW_APP=%VOXWINK_BLENDER%"
if not defined VW_APP if exist "%ProgramFiles%\Blender Foundation\Blender 4.5\blender.exe" set "VW_APP=%ProgramFiles%\Blender Foundation\Blender 4.5\blender.exe"
if not defined VW_APP for /d %%D in ("%ProgramFiles%\Blender Foundation\Blender 5.*") do if exist "%%~fD\blender.exe" set "VW_APP=%%~fD\blender.exe"
if not defined VW_APP for %%E in (blender.exe) do set "VW_APP=%%~$PATH:E"
if not defined VW_APP (
  echo Install Blender 4.5 LTS, or set VOXWINK_BLENDER to blender.exe.
  pause
  exit /b 1
)
if not "%~1"=="" goto own
echo.
echo   VoxWink   /   Blender face capture
echo.
echo   1  ChestnutMC + Steve sample   [first run: get 7 MB from GitHub]
echo   2  My own .blend              [open a file picker]
echo   3  Pip the fox                [offline example, no downloads]
echo   Q  Quit
echo.
choice /C 123Q /N /M "Choose [1/2/3/Q]: "
if errorlevel 4 exit /b
if errorlevel 3 goto pip
if errorlevel 2 goto choose
"%VW_APP%" -b --factory-startup --disable-autoexec --python-exit-code 1 --python "%~dp0sample.py"
if errorlevel 1 (
  echo Could not verify the upstream sample. Check your network or use option 3.
  pause
  exit /b 1
)
echo Allow material shaders to finish compiling on first launch.
start "VoxWink" "%VW_APP%" --factory-startup --disable-autoexec --python-exit-code 1 --python "%~dp0preview.py" -- sample
exit /b
:pip
start "VoxWink" "%VW_APP%" --factory-startup --disable-autoexec --python-exit-code 1 --python "%~dp0preview.py" -- pip
exit /b
:choose
set "VW_ENTRY=%~dp0preview.py"
powershell.exe -NoProfile -STA -Command "Add-Type -AssemblyName System.Windows.Forms; $dlg=New-Object System.Windows.Forms.OpenFileDialog; $dlg.Filter='Blender files (*.blend)|*.blend'; $dlg.Title='Choose a trusted copy for preview'; if ($dlg.ShowDialog() -eq 'OK') { & $env:VW_APP --factory-startup --disable-autoexec --python-exit-code 1 --python $env:VW_ENTRY '--' own $dlg.FileName }"
exit /b
:own
if /i not "%~x1"==".blend" exit /b 1
set "VW_BLEND=%~f1"
:launch
if not exist "%VW_BLEND%" exit /b 1
start "VoxWink" "%VW_APP%" --factory-startup --disable-autoexec --python-exit-code 1 --python "%~dp0preview.py" -- own "%VW_BLEND%"

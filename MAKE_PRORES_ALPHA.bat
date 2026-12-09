@echo off
setlocal EnableDelayedExpansion
title Making ProRes 4444 with alpha
rem Double-click to turn every fill + matte pair in the "masters" folder (files ending _MATTE.mp4 and
rem the file with the same name without _MATTE) into ONE ProRes 4444 .mov with alpha, in a new
rem "prores_alpha" folder. Colour is straight (unpremultiplied) alpha.
rem For premultiplied colour instead, run from a command prompt:  MAKE_PRORES_ALPHA.bat premult
rem Finished files are skipped on re-runs.
cd /d "%~dp0"

if not exist "masters\" (
  echo.
  echo Could not find a "masters" folder next to this file.
  echo Move MAKE_PRORES_ALPHA.bat into the folder that contains "masters", then double-click it again.
  echo.
  pause
  exit /b 1
)

where ffmpeg >nul 2>nul
if errorlevel 1 (
  echo.
  echo ffmpeg is not installed, or Windows has not picked it up yet.
  echo Open PowerShell, paste this line and press Enter:
  echo     winget install --id Gyan.FFmpeg -e
  echo Then close all windows and double-click this file again.
  echo.
  pause
  exit /b 1
)

set "MATTEY=[1:v]format=yuv420p10le,extractplanes=y,lut=c0='clip((val-64)*1023/876\,0\,1023)'"
if /i "%~1"=="premult" (
  set "TAG=PREMULT"
  set "FC=[0:v]scale=in_range=tv:out_range=pc,format=gbrp10le[f];!MATTEY![a];[f][a]alphamerge,format=yuva444p10le[o]"
) else (
  set "TAG=STRAIGHT"
  set "FC=[0:v]scale=in_range=tv:out_range=pc,format=gbrp10le[f];!MATTEY!,split[a1][a2];[f][a1]alphamerge,unpremultiply=inplace=1,format=gbrp10le[u];[u][a2]alphamerge,format=yuva444p10le[o]"
)

set "ROOT=%CD%"
set /a N=0
set /a FAILED=0
echo.
echo Making ProRes 4444 + alpha (!TAG!) from every fill + matte pair in "masters". Each takes a minute or two.
echo.

for /r "%ROOT%\masters" %%F in (*_MATTE.mp4) do (
  set "MATTE=%%~fF"
  set "FILL=!MATTE:_MATTE.mp4=.mp4!"
  set "REL=!FILL:%ROOT%\masters\=!"
  set "OUT=%ROOT%\prores_alpha\!REL:~0,-4!_PRORES4444_!TAG!.mov"
  set "PART=%ROOT%\prores_alpha\!REL:~0,-4!_PRORES4444_!TAG!.partial.mov"
  set /a N+=1
  if not exist "!FILL!" (
    echo [!N!] no fill file next to matte: %%~nxF
    set /a FAILED+=1
  ) else if exist "!OUT!" (
    echo [!N!] already done: !REL!
  ) else (
    for %%D in ("!OUT!") do if not exist "%%~dpD" mkdir "%%~dpD"
    echo [!N!] converting: !REL!
    ffmpeg -hide_banner -loglevel error -stats -nostdin -y -i "!FILL!" -i "!MATTE!" -filter_complex "!FC!" -map "[o]" -c:v prores_ks -profile:v 4 -vendor apl0 -alpha_bits 16 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -an "!PART!"
    if errorlevel 1 (
      echo     FAILED: !REL!
      set /a FAILED+=1
      if exist "!PART!" del "!PART!"
    ) else (
      move /y "!PART!" "!OUT!" >nul
    )
  )
)

echo.
if !N! EQU 0 echo No *_MATTE.mp4 files found in "masters".
if !FAILED! EQU 0 (
  if !N! GTR 0 echo All done. Your ProRes 4444 files are in: "%ROOT%\prores_alpha"
) else (
  echo Finished, but !FAILED! file^(s^) failed. Double-click again to retry them.
)
echo.
pause

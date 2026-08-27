@echo off
REM ==========================================================================
REM SquareLine Studio -> ESPHome build pipeline
REM
REM CHECK BEFORE RUNNING:
REM  1. SQUARELINE_TO_ESPHOME: environment variable pointing to the folder of
REM     the squareline_to_esphome tool. Set it once with:
REM       setx SQUARELINE_TO_ESPHOME "C:\path\to\SquarelineToEsphome"
REM  2. COM6: serial port of the ESP32-S3 board, hard-coded below so the
REM     pipeline runs unattended. Check the actual port in Windows Device
REM     Manager (Ports / COM & LPT) and change it if needed. To pick the
REM     target manually instead (serial port or OTA), drop the
REM     "--device COM6" argument and esphome will prompt.
REM ==========================================================================

if "%SQUARELINE_TO_ESPHOME%"=="" (
    echo [ERROR] SQUARELINE_TO_ESPHOME is not set. See the header of this script.
    exit /b 1
)

pushd "%SQUARELINE_TO_ESPHOME%"
uv run squareline_to_esphome "%~dp0LVGL-design\SquareLine_Project.spj" -o "%~dp0panneau-cinema-lvgl.yaml"
popd

python "%~dp0post_process.py" "%~dp0panneau-cinema-lvgl.yaml"
esphome run --device COM6 --no-logs "%~dp0panneau-cinema.yaml"
echo Pipeline finished successfully.
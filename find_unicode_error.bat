@echo off
title 🔍 Unicode Error Scanner (Safe Line-by-Line)

cd /d "%~dp0"
set "ROOT_DIR=%CD%"

echo ==========================================
echo   🔍 Scanning for UnicodeEncodeErrors (🌐)
echo ==========================================
echo [DEBUG] Scanning directory: %ROOT_DIR%
echo [DEBUG] Writing scanner script...

set "SCRIPT_PATH=%TEMP%\unicode_scanner_final.py"

:: Delete old script if exists
if exist "%SCRIPT_PATH%" del "%SCRIPT_PATH%"

:: Write python code safely line by line
echo import os>> "%SCRIPT_PATH%"
echo import sys>> "%SCRIPT_PATH%"
echo import traceback>> "%SCRIPT_PATH%"
echo.>> "%SCRIPT_PATH%"

echo def find_unicode_encode_error_in_files(root_dir):>> "%SCRIPT_PATH%"
echo     print(f"^n[INFO] Scanning: {root_dir}")>> "%SCRIPT_PATH%"
echo     found = False>> "%SCRIPT_PATH%"
echo     for subdir, _, files in os.walk(root_dir):>> "%SCRIPT_PATH%"
echo         for file in files:>> "%SCRIPT_PATH%"
echo             if file.endswith('.py'):>> "%SCRIPT_PATH%"
echo                 full_path = os.path.join(subdir, file)>> "%SCRIPT_PATH%"
echo                 try:>> "%SCRIPT_PATH%"
echo                     with open(full_path, 'r', encoding='utf-8') as f:>> "%SCRIPT_PATH%"
echo                         lines = f.readlines()>> "%SCRIPT_PATH%"
echo                         for i, line in enumerate(lines):>> "%SCRIPT_PATH%"
echo                             try:>> "%SCRIPT_PATH%"
echo                                 line.encode('charmap')>> "%SCRIPT_PATH%"
echo                             except UnicodeEncodeError as e:>> "%SCRIPT_PATH%"
echo                                 if '\U0001f310' in line:>> "%SCRIPT_PATH%"
echo                                     found = True>> "%SCRIPT_PATH%"
echo                                     print(f"^n❌ Unicode error in: {full_path}:{i+1}")>> "%SCRIPT_PATH%"
echo                                     print(f"   Line: {line.strip()}")>> "%SCRIPT_PATH%"
echo                                     print(f"   Error: {e}")>> "%SCRIPT_PATH%"
echo                 except Exception as read_error:>> "%SCRIPT_PATH%"
echo                     print(f"[WARN] Failed to read {full_path}: {read_error}")>> "%SCRIPT_PATH%"
echo     if not found:>> "%SCRIPT_PATH%"
echo         print("^n✅ No 🌐 Unicode encode issues found.")>> "%SCRIPT_PATH%"
echo.>> "%SCRIPT_PATH%"

echo if __name__ == "__main__":>> "%SCRIPT_PATH%"
echo     try:>> "%SCRIPT_PATH%"
echo         find_unicode_encode_error_in_files(r"%ROOT_DIR%")>> "%SCRIPT_PATH%"
echo     except Exception:>> "%SCRIPT_PATH%"
echo         print("^n[CRITICAL] Unexpected error:")>> "%SCRIPT_PATH%"
echo         traceback.print_exc()>> "%SCRIPT_PATH%"

:: Run the scanner
echo [DEBUG] Executing Python script...
py "%SCRIPT_PATH%"

echo.
echo [DEBUG] Done. Press any key to exit...
pause >nul

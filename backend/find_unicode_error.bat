@echo off
title 🔍 Unicode Error Scanner (Root-Aware)
cd /d "%~dp0"

:: Set project root (where batch file is)
set "ROOT_DIR=%CD%"

echo ==========================================
echo   🔍 Scanning for UnicodeEncodeErrors (🌐)
echo ==========================================
echo [DEBUG] Scanning directory: %ROOT_DIR%
echo [DEBUG] Writing scanner script...

:: Path to Python script
set "SCRIPT_PATH=%TEMP%\unicode_scanner_final.py"

:: Write the Python code safely
(
echo import os
echo import sys
echo import traceback
echo
echo def find_unicode_encode_error_in_files(root_dir):
echo     print(f"\n[INFO] Scanning: {root_dir}")
echo     found = False
echo     for subdir, _, files in os.walk(root_dir):
echo         for file in files:
echo             if file.endswith('.py'):
echo                 full_path = os.path.join(subdir, file)
echo                 try:
echo                     with open(full_path, 'r', encoding='utf-8') as f:
echo                         lines = f.readlines()
echo                         for i, line in enumerate(lines):
echo                             try:
echo                                 line.encode('charmap')
echo                             except UnicodeEncodeError as e:
echo                                 if '\U0001f310' in line:
echo                                     found = True
echo                                     print(f"\n❌ Unicode error in: {full_path}:{i+1}")
echo                                     print(f"   Line: {line.strip()}")
echo                                     print(f"   Error: {e}")
echo                 except Exception as read_error:
echo                     print(f"[WARN] Failed to read {full_path}: {read_error}")
echo     if not found:
echo         print("\n✅ No 🌐 Unicode encode issues found.")
echo
echo if __name__ == "__main__":
echo     try:
echo         find_unicode_encode_error_in_files(r"%ROOT_DIR%")
echo     except Exception:
echo         print("\n[CRITICAL] Unexpected error:")
echo         traceback.print_exc()
) > "%SCRIPT_PATH%"

:: Run the scanner
echo [DEBUG] Executing Python script...
py "%SCRIPT_PATH%"

:: Cleanup / pause
echo.
echo [DEBUG] Done. Press any key to exit...
pause >nul

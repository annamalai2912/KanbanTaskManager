@echo off
REM build.bat - Windows build script for Task Manager
setlocal enabledelayedexpansion

echo 🚀 Task Manager Build Script (Windows)
echo =======================================

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found. Please install Python 3.8+ and add to PATH
    pause
    exit /b 1
)

REM Get Python version
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo ✓ Found Python %PYTHON_VERSION%

REM Parse command line argument
set BUILD_TYPE=%1
if "%BUILD_TYPE%"=="" set BUILD_TYPE=help

if "%BUILD_TYPE%"=="android" goto build_android
if "%BUILD_TYPE%"=="desktop" goto build_desktop
if "%BUILD_TYPE%"=="all" goto build_all
if "%BUILD_TYPE%"=="clean" goto clean
if "%BUILD_TYPE%"=="deps" goto install_deps
if "%BUILD_TYPE%"=="test" goto run_tests
if "%BUILD_TYPE%"=="help" goto show_usage
goto show_usage

:install_deps
echo 📦 Installing Python dependencies...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo ❌ Failed to install dependencies
    pause
    exit /b 1
)
echo ✓ Dependencies installed successfully
goto :eof

:build_android
echo 🤖 Building Android APK...
call :install_deps

REM Check if buildozer is installed
python -c "import buildozer" >nul 2>&1
if errorlevel 1 (
    echo 📥 Installing Buildozer...
    python -m pip install buildozer cython
)

REM Note: Buildozer on Windows requires WSL or Linux subsystem
echo ⚠️  Note: Android building on Windows requires WSL or Linux environment
echo    Consider using the Linux build script in WSL for Android builds
echo.
echo    For Windows-only development, use: build.bat desktop
pause
goto :eof

:build_desktop
echo 🖥️  Building desktop executable...
call :install_deps

REM Check if PyInstaller is installed
python -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo 📥 Installing PyInstaller...
    python -m pip install pyinstaller
)

echo 🔨 Creating Windows executable...
python -m PyInstaller --onefile --windowed ^
    --name="TaskManager" ^
    --add-data="*.py;." ^
    --icon=icon.ico ^
    main.py

if exist "dist\TaskManager.exe" (
    echo ✓ Desktop executable built successfully!
    echo 📂 Location: dist\TaskManager.exe
) else (
    echo ❌ Desktop build failed
    pause
    exit /b 1
)
goto :eof

:build_all
echo 🌐 Building for all platforms...
call :build_desktop
echo.
echo ⚠️  Android build requires WSL/Linux - run build.sh in WSL for Android APK
goto :eof

:clean
echo 🧹 Cleaning build artifacts...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist *.spec del *.spec
if exist .buildozer rmdir /s /q .buildozer
if exist bin rmdir /s /q bin
if exist tasks.db del tasks.db
if exist __pycache__ rmdir /s /q __pycache__
echo ✓ Build artifacts cleaned
goto :eof

:run_tests
echo 🧪 Running tests...
call :install_deps

if exist test_main.py (
    python -m pytest test_main.py -v
) else (
    echo ⚠️  No tests found (test_main.py)
    echo 🔍 Running basic import test...
    python -c "
import sys
sys.path.append('.')
try:
    from main import TaskManagerApp, DatabaseManager
    print('✓ Main modules import successfully')
except Exception as e:
    print(f'✗ Import failed: {e}')
    sys.exit(1)
"
)
echo ✓ Tests completed
goto :eof

:show_usage
echo.
echo Usage: build.bat [OPTION]
echo.
echo Options:
echo   android    Build Android APK (requires WSL)
echo   desktop    Build Windows desktop executable
echo   all        Build for all available platforms
echo   clean      Clean build artifacts
echo   deps       Install dependencies only
echo   test       Run tests
echo   help       Show this help message
echo.
echo Examples:
echo   build.bat desktop    # Build Windows .exe
echo   build.bat deps       # Install dependencies
echo   build.bat clean      # Clean build files
echo.
goto :eof

REM End of script
pause
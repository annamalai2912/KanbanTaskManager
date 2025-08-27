#!/bin/bash
# build.sh - Unix/Linux/macOS build script for Task Manager

set -e  # Exit on any error

echo "🚀 Task Manager Build Script"
echo "=========================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check Python version
check_python() {
    print_status "Checking Python version..."
    if command -v python3 &> /dev/null; then
        PYTHON_CMD="python3"
    elif command -v python &> /dev/null; then
        PYTHON_CMD="python"
    else
        print_error "Python not found. Please install Python 3.8+"
        exit 1
    fi
    
    PYTHON_VERSION=$($PYTHON_CMD --version 2>&1)
    print_success "Found $PYTHON_VERSION"
}

# Install dependencies
install_deps() {
    print_status "Installing Python dependencies..."
    $PYTHON_CMD -m pip install --upgrade pip
    $PYTHON_CMD -m pip install -r requirements.txt
    print_success "Dependencies installed"
}

# Build Android APK
build_android() {
    print_status "Building Android APK..."
    
    if ! command -v buildozer &> /dev/null; then
        print_status "Installing Buildozer..."
        $PYTHON_CMD -m pip install buildozer
        $PYTHON_CMD -m pip install cython
    fi
    
    # Check for Android SDK/NDK
    if [[ ! -d "$HOME/.buildozer" ]]; then
        print_warning "First time build - this will download Android SDK/NDK (several GB)"
        print_status "This may take 30-60 minutes depending on your internet connection"
        read -p "Continue? (y/N): " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            print_status "Skipping Android build"
            return
        fi
    fi
    
    # Initialize buildozer if needed
    if [[ ! -f "buildozer.spec" ]]; then
        print_status "Initializing buildozer..."
        buildozer init
    fi
    
    print_status "Building debug APK..."
    buildozer android debug
    
    if [[ -f "bin/taskmanager-*-debug.apk" ]]; then
        print_success "Android APK built successfully!"
        print_status "APK location: bin/taskmanager-*-debug.apk"
    else
        print_error "APK build failed"
        exit 1
    fi
}

# Build desktop executable
build_desktop() {
    print_status "Building desktop executable..."
    
    # Install PyInstaller if needed
    if ! $PYTHON_CMD -c "import PyInstaller" 2>/dev/null; then
        print_status "Installing PyInstaller..."
        $PYTHON_CMD -m pip install pyinstaller
    fi
    
    # Create executable
    print_status "Creating executable..."
    
    # Determine OS for specific flags
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        $PYTHON_CMD -m PyInstaller --onefile --windowed \
            --name="TaskManager" \
            --add-data="*.py:." \
            main.py
    else
        # Linux/Unix
        $PYTHON_CMD -m PyInstaller --onefile --windowed \
            --name="TaskManager" \
            --add-data="*.py:." \
            main.py
    fi
    
    if [[ -f "dist/TaskManager" ]] || [[ -f "dist/TaskManager.exe" ]]; then
        print_success "Desktop executable built successfully!"
        print_status "Executable location: dist/"
    else
        print_error "Desktop build failed"
        exit 1
    fi
}

# Clean build artifacts
clean() {
    print_status "Cleaning build artifacts..."
    rm -rf .buildozer/
    rm -rf bin/
    rm -f tasks.db
    print_success "Build artifacts cleaned"
}

# Show usage
show_usage() {
    echo "Usage: $0 [OPTION]"
    echo ""
    echo "Options:"
    echo "  android    Build Android APK"
    echo "  desktop    Build desktop executable"
    echo "  all        Build for all platforms"
    echo "  clean      Clean build artifacts"
    echo "  deps       Install dependencies only"
    echo "  test       Run tests"
    echo "  help       Show this help message"
}

# Run tests
run_tests() {
    print_status "Running tests..."
    if [[ -f "test_main.py" ]]; then
        $PYTHON_CMD -m pytest test_main.py -v
    else
        print_warning "No tests found (test_main.py)"
        # Run basic import test
        $PYTHON_CMD -c "
import sys
sys.path.append('.')
try:
    from main import TaskManagerApp, DatabaseManager
    print('✓ Main modules import successfully')
except Exception as e:
    print(f'✗ Import failed: {e}')
    sys.exit(1)
"
    fi
    print_success "Tests completed"
}

# Main execution
main() {
    check_python
    
    case "${1:-help}" in
        "android")
            install_deps
            build_android
            ;;
        "desktop")
            install_deps
            build_desktop
            ;;
        "all")
            install_deps
            build_desktop
            build_android
            ;;
        "clean")
            clean
            ;;
        "deps")
            install_deps
            ;;
        "test")
            install_deps
            run_tests
            ;;
        "help"|*)
            show_usage
            ;;
    esac
}

# Run main function
main "$@" build/
    rm -rf dist/
    rm -rf *.spec
    rm -rf
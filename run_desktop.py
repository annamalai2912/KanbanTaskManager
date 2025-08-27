#!/usr/bin/env python3
"""
Desktop Launcher for Task Manager Application
Provides desktop-specific optimizations and configurations
"""

import os
import sys
from pathlib import Path

# Add current directory to path for imports
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Desktop-specific Kivy configuration
os.environ['KIVY_WINDOW_ICON'] = str(current_dir / 'icon.png') if (current_dir / 'icon.png').exists() else ''
os.environ['KIVY_WINDOW'] = 'sdl2'  # Use SDL2 for better desktop performance

# Set default window size for desktop
os.environ['KIVY_METRICS_DENSITY'] = '1'
os.environ['KIVY_METRICS_FONTSCALE'] = '1'

# Desktop window configuration
DESKTOP_CONFIG = {
    'title': 'Task Manager',
    'width': 400,
    'height': 700,
    'minimum_width': 350,
    'minimum_height': 600,
    'resizable': True,
    'borderless': False,
}

def setup_desktop_window():
    """Configure Kivy window for desktop use"""
    from kivy.config import Config
    
    # Window configuration
    Config.set('graphics', 'width', str(DESKTOP_CONFIG['width']))
    Config.set('graphics', 'height', str(DESKTOP_CONFIG['height']))
    Config.set('graphics', 'minimum_width', str(DESKTOP_CONFIG['minimum_width']))
    Config.set('graphics', 'minimum_height', str(DESKTOP_CONFIG['minimum_height']))
    Config.set('graphics', 'resizable', str(int(DESKTOP_CONFIG['resizable'])))
    Config.set('graphics', 'borderless', str(int(DESKTOP_CONFIG['borderless'])))
    
    # Input configuration for desktop
    Config.set('input', 'mouse', 'mouse,multitouch_on_demand')
    
    # Graphics optimization for desktop
    Config.set('graphics', 'multisamples', '0')  # Disable multisampling for better performance
    
    # Keyboard shortcuts
    Config.set('kivy', 'keyboard_mode', 'systemandmulti')
    
    # Write config
    Config.write()

def create_desktop_shortcut():
    """Create desktop shortcut (Windows/Linux)"""
    try:
        import platform
        system = platform.system().lower()
        
        if system == 'windows':
            create_windows_shortcut()
        elif system == 'linux':
            create_linux_shortcut()
        else:
            print(f"Desktop shortcut not supported for {system}")
            
    except Exception as e:
        print(f"Could not create desktop shortcut: {e}")

def create_windows_shortcut():
    """Create Windows desktop shortcut"""
    try:
        import winshell
        from win32com.client import Dispatch
        
        desktop = winshell.desktop()
        shortcut_path = os.path.join(desktop, "Task Manager.lnk")
        
        shell = Dispatch('WScript.Shell')
        shortcut = shell.CreateShortCut(shortcut_path)
        shortcut.Targetpath = sys.executable
        shortcut.Arguments = str(current_dir / 'run_desktop.py')
        shortcut.WorkingDirectory = str(current_dir)
        shortcut.IconLocation = str(current_dir / 'icon.ico') if (current_dir / 'icon.ico').exists() else sys.executable
        shortcut.save()
        
        print(f"Desktop shortcut created: {shortcut_path}")
        
    except ImportError:
        print("winshell not available - install with: pip install winshell pywin32")
    except Exception as e:
        print(f"Error creating Windows shortcut: {e}")

def create_linux_shortcut():
    """Create Linux desktop shortcut (.desktop file)"""
    try:
        desktop_dir = Path.home() / 'Desktop'
        if not desktop_dir.exists():
            desktop_dir = Path.home() / '.local' / 'share' / 'applications'
        
        desktop_file = desktop_dir / 'task-manager.desktop'
        
        icon_path = current_dir / 'icon.png'
        if not icon_path.exists():
            icon_path = 'applications-office'  # Use system icon
        
        desktop_content = f"""[Desktop Entry]
Version=1.0
Type=Application
Name=Task Manager
Comment=Cross-platform Task Manager
Exec={sys.executable} {current_dir / 'run_desktop.py'}
Icon={icon_path}
Terminal=false
Categories=Office;Productivity;
StartupNotify=true
"""
        
        with open(desktop_file, 'w') as f:
            f.write(desktop_content)
        
        # Make executable
        os.chmod(desktop_file, 0o755)
        
        print(f"Desktop shortcut created: {desktop_file}")
        
    except Exception as e:
        print(f"Error creating Linux shortcut: {e}")

def check_dependencies():
    """Check if all dependencies are available"""
    missing_deps = []
    
    try:
        import kivy
        print(f"✓ Kivy {kivy.__version__}")
    except ImportError:
        missing_deps.append('kivy')
    
    try:
        import plyer
        print(f"✓ Plyer available")
    except ImportError:
        print("⚠ Plyer not available - notifications will be disabled")
    
    try:
        import sqlite3
        print("✓ SQLite3 available")
    except ImportError:
        missing_deps.append('sqlite3')
    
    if missing_deps:
        print(f"\n❌ Missing dependencies: {', '.join(missing_deps)}")
        print("Install with: pip install -r requirements.txt")
        return False
    
    return True

def main():
    """Main entry point for desktop launcher"""
    print("🚀 Starting Task Manager Desktop Application...")
    print("=" * 50)
    
    # Check dependencies
    if not check_dependencies():
        input("Press Enter to exit...")
        return
    
    # Setup desktop configuration
    print("⚙️  Configuring desktop environment...")
    setup_desktop_window()
    
    # Import and run the main application
    try:
        print("📱 Launching Task Manager...")
        from main import KanbanTaskManagerApp

        app = KanbanTaskManagerApp()

        # Desktop-specific app configuration
        app.title = DESKTOP_CONFIG['title']
        
        # Add keyboard shortcuts
        def on_key_down(window, keycode, text, modifiers):
            """Handle keyboard shortcuts"""
            if modifiers == ['ctrl']:
                if keycode == 110:  # Ctrl+N
                    app.show_task_dialog()
                    return True
                elif keycode == 113:  # Ctrl+Q
                    app.stop()
                    return True
            return False
        
        # Bind keyboard events after app starts
        from kivy.core.window import Window
        Window.bind(on_key_down=on_key_down)
        
        # Run the application
        app.run()
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Make sure main.py is in the same directory as this script")
        input("Press Enter to exit...")
    except Exception as e:
        print(f"❌ Error running application: {e}")
        import traceback
        traceback.print_exc()
        input("Press Enter to exit...")

def install_as_service():
    """Install as desktop application (optional)"""
    print("🔧 Desktop Integration Options:")
    print("1. Create desktop shortcut")
    print("2. Run application")
    print("3. Exit")
    
    try:
        choice = input("\nEnter choice (1-3): ").strip()
        
        if choice == '1':
            create_desktop_shortcut()
            input("Press Enter to continue...")
        elif choice == '2':
            main()
        elif choice == '3':
            return
        else:
            print("Invalid choice")
            
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
        return

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--install':
        install_as_service()
    else:
        main()
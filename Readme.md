# 📱 Kanaban Task Manager - Cross-Platform Mobile & Desktop App

A feature-rich, cross-platform Task Manager application built with **Kivy** for Android, iOS, Windows, macOS, and Linux.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![Kivy](https://img.shields.io/badge/Kivy-2.2.0+-green.svg)
![Platform](https://img.shields.io/badge/Platform-Android%20%7C%20iOS%20%7C%20Desktop-lightgrey.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## ✨ Features

### 📋 Kanaban Task Management
- ✅ **Add, edit, delete tasks** with rich details
- 📝 Task **title, description, category, priority, and due date**
- ☑️ **Drag & drop tasks between columns (planned/future enhancement)Mark tasks as completed** with checkbox or swipe gesture
- 🎨 **Color-coded priorities** (Red=High, Orange=Medium, Green=Low)
- 📱 **Mobile-friendly interface** with touch gestures

### 📊 Organization
- 📂 **Group tasks by categories** (Work, Personal, custom categories)
- 🏷️ **Filter tasks** by completion status and category
- 📅 **Due date tracking** with date picker support
- 📈 **Category overview** with task counts

### 💾 Data Management
- 🗄️ **SQLite database** for reliable local storage
- 📤 **Export tasks** to JSON or CSV formats
- 🔄 **Real-time updates** across all screens
- 💽 **Persistent storage** - data survives app restarts

### 🔔 Notifications
- 📢 **Cross-platform notifications** via Plyer
- ✅ **Task completion alerts**
- 🗑️ **Task deletion confirmations**
- ➕ **New task creation notifications**

### 🎨 User Interface
- 🌟 **Modern, intuitive design** with smooth animations
- 🚀 **Floating action button** for quick task creation
- 📱 **Bottom navigation** for easy screen switching
- 🎯 **Responsive layout** adapts to different screen sizes
- 🌙 **Visual priority indicators** with color coding

## 🚀 Quick Start

### Prerequisites
- **Python 3.8+**
- **pip** (Python package manager)

### Installation

1. **Clone the repository:**
```bash
git clone https://github.com/yourusername/task-manager.git
cd task-manager
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Run the application:**
```bash
python main.py
```

## 📱 Building for Mobile

### Android APK

1. **Install Buildozer:**
```bash
pip install buildozer
```

2. **Initialize Buildozer (first time only):**
```bash
buildozer init
```

3. **Build APK:**
```bash
buildozer android debug
```

4. **Build for release:**
```bash
buildozer android release
```

### iOS (macOS only)

1. **Install kivy-ios:**
```bash
pip install kivy-ios
```

2. **Build iOS package:**
```bash
toolchain build python3 kivy
toolchain create TaskManager /path/to/your/app
```

## 🖥️ Building for Desktop

### Using PyInstaller

1. **Install PyInstaller:**
```bash
pip install pyinstaller
```

2. **Create executable:**
```bash
pyinstaller --onefile --windowed main.py
```

### Using setup.py

1. **Install in development mode:**
```bash
pip install -e .
```

2. **Build distribution:**
```bash
python setup.py sdist bdist_wheel
```

## 📖 Usage Guide

### Adding Tasks
1. Tap the **floating "+" button** on the home screen
2. Fill in task details:
   - **Title** (required)
   - **Description** (optional)
   - **Category** (Personal, Work, or custom)
   - **Priority** (High, Medium, Low)
   - **Due Date** (YYYY-MM-DD format)
3. Tap **"Add"** to save

### Managing Tasks
- **Complete a task:** Check the checkbox next to the task
- **Edit a task:** Tap the **"Edit"** button on any task
- **Delete a task:** Tap the **"Del"** button and confirm
- **View by category:** Use the **Categories** tab
- **See completed tasks:** Use the **Completed** tab

### Exporting Data
1. Go to the **Home** screen
2. Tap the **"Export"** button in the action bar
3. Choose **JSON** or **CSV** format
4. Files are saved in the app directory

## 🏗️ Architecture

### Project Structure
```
task-manager/
├── main.py                 # Main application entry point
├── buildozer.spec         # Android/mobile build configuration
├── setup.py               # Desktop packaging configuration
├── requirements.txt       # Python dependencies
├── README.md             # This documentation
├── tasks.db              # SQLite database (created at runtime)
└── exported_files/       # Export destination (created at runtime)
```

### Key Components

#### `DatabaseManager`
- Handles SQLite operations
- CRUD operations for tasks
- Data export functionality
- Database schema management

#### `TaskWidget`
- Custom Kivy widget for task display
- Color-coded priority visualization
- Interactive edit/delete buttons
- Completion status management

#### `Screen Classes`
- **HomeScreen:** Main task list with floating add button
- **CategoriesScreen:** Category overview with task counts
- **CompletedScreen:** Completed tasks management

#### `TaskManagerApp`
- Main application controller
- Screen navigation management
- Dialog handling for add/edit operations
- Notification management

## 🛠️ Technical Details

### Dependencies
- **Kivy 2.2.0+:** Cross-platform GUI framework
- **Plyer 2.1.0+:** Cross-platform Python library for accessing hardware
- **SQLite3:** Built-in Python database (no additional installation required)

### Database Schema
```sql
CREATE TABLE tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    category TEXT DEFAULT 'Personal',
    priority TEXT DEFAULT 'Medium',
    due_date TEXT,
    completed INTEGER DEFAULT 0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);
```

### Supported Platforms
- **Android:** API 21+ (Android 5.0+)
- **iOS:** iOS 10+
- **Windows:** Windows 10+
- **macOS:** macOS 10.14+
- **Linux:** Most modern distributions

## 🎨 Customization

### Adding New Categories
Categories are automatically created when you type a new category name in the task dialog. They appear in the Categories screen once tasks are assigned to them.

### Modifying Colors
Priority colors can be changed in the `TaskWidget` class:

```python
priority_colors = {
    'High': [1, 0.3, 0.3, 0.9],    # Red
    'Medium': [1, 0.7, 0.2, 0.9],  # Orange  
    'Low': [0.3, 0.8, 0.3, 0.9]    # Green
}
```

### Custom Notifications
Modify notification messages in the respective methods throughout `main.py`.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -am 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Setup
```bash
# Install development dependencies
pip install -e .[dev]

# Run tests
pytest

# Format code
black main.py

# Lint code
flake8 main.py
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🐛 Known Issues & Limitations

- **Date picker:** Currently uses text input (YYYY-MM-DD format) instead of native date picker
- **Notifications:** Require Plyer library; may not work on all platforms
- **File exports:** Saved to app directory; location varies by platform
- **Gestures:** Swipe gestures not yet implemented (planned for future release)

## 🔮 Future Enhancements

- [ ] Native date/time picker widgets
- [ ] Swipe gestures for task actions
- [ ] Task reminders and alarms
- [ ] Cloud synchronization
- [ ] Task attachments and notes
- [ ] Advanced filtering and search
- [ ] Dark/light theme toggle
- [ ] Task templates and recurring tasks
- [ ] Time tracking and productivity analytics

## 📞 Support

- **Issues:** [GitHub Issues](https://github.com/yourusername/task-manager/issues)
- **Documentation:** [Wiki](https://github.com/yourusername/task-manager/wiki)
- **Discussions:** [GitHub Discussions](https://github.com/yourusername/task-manager/discussions)

---

**Built with ❤️ using Kivy framework**

*Cross-platform • Mobile-first • Production-ready*
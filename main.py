#!/usr/bin/env python3
"""
Kanban Task Manager with GitHub Contribution Tracker
Built with Kivy for Android, iOS, Windows, macOS, Linux

Main application entry point.
"""

import os
import sys
from datetime import datetime, date, timedelta
import json
import sqlite3
import csv
import requests
from typing import List, Dict, Optional
import calendar

# Kivy imports
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.screenmanager import ScreenManager, Screen, SlideTransition
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.checkbox import CheckBox
from kivy.uix.spinner import Spinner
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.relativelayout import RelativeLayout
from kivy.uix.dropdown import DropDown
from kivy.uix.actionbar import ActionBar, ActionView, ActionPrevious, ActionButton
from kivy.uix.tabbedpanel import TabbedPanel, TabbedPanelItem
from kivy.uix.progressbar import ProgressBar
from kivy.animation import Animation
from kivy.metrics import dp
from kivy.utils import platform
from kivy.clock import Clock
from kivy.storage.jsonstore import JsonStore
from kivy.vector import Vector
from kivy.graphics import Color, RoundedRectangle, Line

# Plyer for notifications
try:
    from plyer import notification
    NOTIFICATIONS_AVAILABLE = True
except ImportError:
    NOTIFICATIONS_AVAILABLE = False
    print("Plyer not available - notifications disabled")


class DatabaseManager:
    """Enhanced database manager with Kanban columns and GitHub tracking"""
    
    def __init__(self, db_path: str = "kanban_tasks.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize the SQLite database with enhanced schema"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Tasks table with Kanban column support
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                category TEXT DEFAULT 'Personal',
                priority TEXT DEFAULT 'Medium',
                due_date TEXT,
                column_name TEXT DEFAULT 'To Do',
                story_points INTEGER DEFAULT 1,
                labels TEXT DEFAULT '',
                assignee TEXT DEFAULT '',
                completed INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # GitHub activity tracking table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS github_activity (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                commits INTEGER DEFAULT 0,
                pull_requests INTEGER DEFAULT 0,
                issues INTEGER DEFAULT 0,
                contributions INTEGER DEFAULT 0,
                streak_count INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Productivity metrics table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS productivity_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                tasks_completed INTEGER DEFAULT 0,
                story_points_completed INTEGER DEFAULT 0,
                focus_time_minutes INTEGER DEFAULT 0,
                productivity_score REAL DEFAULT 0.0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_task(self, title: str, description: str = "", category: str = "Personal", 
                 priority: str = "Medium", due_date: str = "", column: str = "To Do",
                 story_points: int = 1, labels: str = "", assignee: str = "") -> int:
        """Add a new task to database with Kanban support"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO tasks (title, description, category, priority, due_date, 
                             column_name, story_points, labels, assignee)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (title, description, category, priority, due_date, column, 
              story_points, labels, assignee))
        
        task_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return task_id
    
    def get_tasks(self, category: str = None, column: str = None, completed: bool = None) -> List[Dict]:
        """Retrieve tasks with Kanban column filtering"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        query = "SELECT * FROM tasks"
        params = []
        conditions = []
        
        if category:
            conditions.append("category = ?")
            params.append(category)
        
        if column:
            conditions.append("column_name = ?")
            params.append(column)
            
        if completed is not None:
            conditions.append("completed = ?")
            params.append(1 if completed else 0)
        
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        
        query += " ORDER BY created_at DESC"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        
        tasks = []
        for row in rows:
            tasks.append({
                'id': row[0], 'title': row[1], 'description': row[2], 'category': row[3],
                'priority': row[4], 'due_date': row[5], 'column_name': row[6],
                'story_points': row[7], 'labels': row[8], 'assignee': row[9],
                'completed': bool(row[10]), 'created_at': row[11], 'updated_at': row[12]
            })
        
        return tasks
    
    def update_task(self, task_id: int, **kwargs):
        """Update a task with enhanced properties"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        valid_fields = ['title', 'description', 'category', 'priority', 'due_date', 
                       'column_name', 'story_points', 'labels', 'assignee', 'completed']
        
        set_clauses = []
        params = []
        
        for key, value in kwargs.items():
            if key in valid_fields:
                set_clauses.append(f"{key} = ?")
                params.append(value)
        
        if set_clauses:
            set_clauses.append("updated_at = CURRENT_TIMESTAMP")
            params.append(task_id)
            
            query = f"UPDATE tasks SET {', '.join(set_clauses)} WHERE id = ?"
            cursor.execute(query, params)
            conn.commit()
        
        conn.close()
    
    def delete_task(self, task_id: int):
        """Delete a task from database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        conn.commit()
        conn.close()
    
    def get_kanban_columns(self) -> List[str]:
        """Get standard Kanban columns"""
        return ['Backlog', 'To Do', 'In Progress', 'Review', 'Done']
    
    def move_task_to_column(self, task_id: int, new_column: str):
        """Move task to different Kanban column"""
        self.update_task(task_id, column_name=new_column)
        
        # Auto-complete task when moved to Done
        if new_column == 'Done':
            self.update_task(task_id, completed=True)
            self.update_productivity_metrics(1)  # Update daily metrics
    
    def get_categories(self) -> List[str]:
        """Get all unique categories from database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT category FROM tasks ORDER BY category")
        categories = [row[0] for row in cursor.fetchall()]
        conn.close()
        return categories if categories else ['Personal', 'Work', 'Learning']
    
    def update_productivity_metrics(self, tasks_completed: int, story_points: int = 0):
        """Update daily productivity metrics"""
        today = date.today().isoformat()
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Check if record exists for today
        cursor.execute("SELECT * FROM productivity_metrics WHERE date = ?", (today,))
        existing = cursor.fetchone()
        
        if existing:
            # Update existing record
            new_tasks = existing[2] + tasks_completed
            new_points = existing[3] + story_points
            cursor.execute('''
                UPDATE productivity_metrics 
                SET tasks_completed = ?, story_points_completed = ?
                WHERE date = ?
            ''', (new_tasks, new_points, today))
        else:
            # Create new record
            cursor.execute('''
                INSERT INTO productivity_metrics (date, tasks_completed, story_points_completed)
                VALUES (?, ?, ?)
            ''', (today, tasks_completed, story_points))
        
        conn.commit()
        conn.close()
    
    def get_productivity_stats(self, days: int = 30) -> Dict:
        """Get productivity statistics for last N days"""
        end_date = date.today()
        start_date = end_date - timedelta(days=days)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT date, tasks_completed, story_points_completed
            FROM productivity_metrics 
            WHERE date BETWEEN ? AND ?
            ORDER BY date DESC
        ''', (start_date.isoformat(), end_date.isoformat()))
        
        results = cursor.fetchall()
        conn.close()
        
        total_tasks = sum(row[1] for row in results)
        total_points = sum(row[2] for row in results)
        active_days = len(results)
        
        return {
            'total_tasks': total_tasks,
            'total_story_points': total_points,
            'active_days': active_days,
            'avg_tasks_per_day': total_tasks / max(active_days, 1),
            'current_streak': self.calculate_current_streak()
        }
    
    def calculate_current_streak(self) -> int:
        """Calculate current productivity streak"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT date FROM productivity_metrics 
            WHERE tasks_completed > 0 
            ORDER BY date DESC
        ''')
        
        dates = [datetime.strptime(row[0], '%Y-%m-%d').date() for row in cursor.fetchall()]
        conn.close()
        
        if not dates:
            return 0
        
        streak = 0
        current_date = date.today()
        
        for task_date in dates:
            if task_date == current_date or task_date == current_date - timedelta(days=streak):
                streak += 1
                current_date = task_date
            else:
                break
        
        return streak
    
    def export_to_json(self, filepath: str):
        """Export all data to JSON file"""
        tasks = self.get_tasks()
        stats = self.get_productivity_stats()
        
        export_data = {
            'tasks': tasks,
            'productivity_stats': stats,
            'export_date': datetime.now().isoformat()
        }
        
        with open(filepath, 'w') as f:
            json.dump(export_data, f, indent=2, default=str)
    
    def export_to_csv(self, filepath: str):
        """Export tasks to CSV file"""
        tasks = self.get_tasks()
        if tasks:
            with open(filepath, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=tasks[0].keys())
                writer.writeheader()
                writer.writerows(tasks)


class KanbanTaskCard(BoxLayout):
    """Enhanced task card widget for Kanban board"""
    
    def __init__(self, task_data: Dict, app_instance, **kwargs):
        super().__init__(**kwargs)
        self.task_data = task_data
        self.app = app_instance
        self.orientation = 'vertical'
        self.size_hint_y = None
        self.height = dp(120)
        self.spacing = dp(5)
        self.padding = dp(8)
        
        # Priority colors with enhanced scheme
        priority_colors = {
            'Critical': [0.9, 0.2, 0.2, 0.95],  # Dark Red
            'High': [1, 0.4, 0.3, 0.9],         # Red
            'Medium': [1, 0.7, 0.2, 0.9],       # Orange
            'Low': [0.3, 0.8, 0.3, 0.9],        # Green
            'Lowest': [0.7, 0.7, 0.7, 0.9]      # Gray
        }
        
        # Create card background with rounded corners
        with self.canvas.before:
            Color(*priority_colors.get(task_data['priority'], [0.8, 0.8, 0.8, 0.9]))
            self.bg_rect = RoundedRectangle(radius=[12,])
        
        self.bind(pos=self.update_bg, size=self.update_bg)
        
        # Header with title and priority
        header_layout = BoxLayout(orientation='horizontal', size_hint_y=0.4, spacing=dp(5))
        
        title_label = Label(
            text=task_data['title'],
            font_size='14sp',
            bold=True,
            color=[1, 1, 1, 1],
            halign='left',
            valign='middle',
            text_size=(dp(200), None)
        )
        header_layout.add_widget(title_label)
        
        # Story points badge
        if task_data.get('story_points', 1) > 0:
            points_label = Label(
                text=f"{task_data['story_points']}SP",
                font_size='11sp',
                color=[1, 1, 1, 1],
                size_hint_x=None,
                width=dp(35),
                halign='center',
                bold=True
            )
            header_layout.add_widget(points_label)
        
        self.add_widget(header_layout)
        
        # Description (if available)
        if task_data.get('description'):
            desc_label = Label(
                text=task_data['description'][:50] + "..." if len(task_data['description']) > 50 else task_data['description'],
                font_size='12sp',
                color=[0.9, 0.9, 0.9, 1],
                size_hint_y=0.3,
                text_size=(dp(250), None),
                halign='left'
            )
            self.add_widget(desc_label)
        
        # Footer with category and due date
        footer_layout = BoxLayout(orientation='horizontal', size_hint_y=0.3, spacing=dp(5))
        
        category_label = Label(
            text=f"[{task_data['category']}]",
            font_size='11sp',
            color=[0.8, 0.8, 0.8, 1],
            halign='left'
        )
        footer_layout.add_widget(category_label)
        
        if task_data.get('due_date'):
            due_label = Label(
                text=f"Due: {task_data['due_date']}",
                font_size='11sp',
                color=[1, 0.8, 0.8, 1],
                size_hint_x=None,
                width=dp(80),
                halign='right'
            )
            footer_layout.add_widget(due_label)
        
        self.add_widget(footer_layout)
        
        # Add touch/click handling
        self.bind(on_touch_down=self.on_card_touch)
    
    def update_bg(self, *args):
        """Update background rectangle"""
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size
    
    def on_card_touch(self, touch, instance):
        """Handle card touch events"""
        if self.collide_point(*touch.pos):
            self.show_task_menu()
            return True
        return False
    
    def show_task_menu(self):
        """Show task action menu"""
        content = BoxLayout(orientation='vertical', spacing=dp(10))
        
        # Task actions
        edit_btn = Button(text='Edit Task', size_hint_y=None, height=dp(40))
        move_btn = Button(text='Move to Column', size_hint_y=None, height=dp(40))
        delete_btn = Button(text='Delete Task', size_hint_y=None, height=dp(40), 
                           background_color=[1, 0.3, 0.3, 1])
        
        edit_btn.bind(on_press=self.edit_task)
        move_btn.bind(on_press=self.show_move_menu)
        delete_btn.bind(on_press=self.delete_task)
        
        content.add_widget(edit_btn)
        content.add_widget(move_btn)
        content.add_widget(delete_btn)
        
        self.popup = Popup(
            title=f"Task: {self.task_data['title']}",
            content=content,
            size_hint=(None, None),
            size=(dp(250), dp(200))
        )
        self.popup.open()
    
    def edit_task(self, instance):
        """Edit task"""
        self.popup.dismiss()
        self.app.show_task_dialog(self.task_data)
    
    def show_move_menu(self, instance):
        """Show column move options"""
        self.popup.dismiss()
        
        content = BoxLayout(orientation='vertical', spacing=dp(5))
        columns = self.app.db.get_kanban_columns()
        
        for column in columns:
            if column != self.task_data['column_name']:
                btn = Button(text=f"Move to {column}", size_hint_y=None, height=dp(35))
                btn.bind(on_press=lambda x, col=column: self.move_to_column(col))
                content.add_widget(btn)
        
        move_popup = Popup(
            title='Move Task',
            content=content,
            size_hint=(None, None),
            size=(dp(200), dp(250))
        )
        move_popup.open()
    
    def move_to_column(self, column: str):
        """Move task to specified column"""
        self.app.db.move_task_to_column(self.task_data['id'], column)
        self.app.refresh_kanban_board()
        
        if NOTIFICATIONS_AVAILABLE:
            notification.notify(
                title="Task Moved",
                message=f"Moved '{self.task_data['title']}' to {column}",
                timeout=2
            )
    
    def delete_task(self, instance):
        """Delete task with confirmation"""
        self.popup.dismiss()
        
        def confirm_delete(confirm_instance):
            self.app.db.delete_task(self.task_data['id'])
            delete_popup.dismiss()
            self.app.refresh_kanban_board()
            
            if NOTIFICATIONS_AVAILABLE:
                notification.notify(
                    title="Task Deleted",
                    message=f"'{self.task_data['title']}' has been deleted",
                    timeout=2
                )
        
        content = BoxLayout(orientation='vertical', spacing=dp(10))
        content.add_widget(Label(text=f"Delete '{self.task_data['title']}'?"))
        
        btn_layout = BoxLayout(orientation='horizontal')
        cancel_btn = Button(text='Cancel')
        delete_btn = Button(text='Delete', background_color=[1, 0.3, 0.3, 1])
        
        cancel_btn.bind(on_press=lambda x: delete_popup.dismiss())
        delete_btn.bind(on_press=confirm_delete)
        
        btn_layout.add_widget(cancel_btn)
        btn_layout.add_widget(delete_btn)
        content.add_widget(btn_layout)
        
        delete_popup = Popup(
            title='Confirm Delete',
            content=content,
            size_hint=(None, None),
            size=(dp(250), dp(150))
        )
        delete_popup.open()


class KanbanColumn(BoxLayout):
    """Kanban column widget"""
    
    def __init__(self, column_name: str, app_instance, **kwargs):
        super().__init__(**kwargs)
        self.column_name = column_name
        self.app = app_instance
        self.orientation = 'vertical'
        self.spacing = dp(5)
        self.padding = dp(5)
        
        # Column colors
        column_colors = {
            'Backlog': [0.6, 0.6, 0.6, 0.3],
            'To Do': [0.3, 0.5, 0.8, 0.3],
            'In Progress': [0.8, 0.6, 0.2, 0.3],
            'Review': [0.7, 0.4, 0.7, 0.3],
            'Done': [0.3, 0.7, 0.3, 0.3]
        }
        
        # Column background
        with self.canvas.before:
            Color(*column_colors.get(column_name, [0.5, 0.5, 0.5, 0.3]))
            self.bg_rect = RoundedRectangle(radius=[8,])
        
        self.bind(pos=self.update_bg, size=self.update_bg)
        
        # Column header
        header_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(40))
        
        self.title_label = Label(
            text=column_name,
            font_size='16sp',
            bold=True,
            color=[0.2, 0.2, 0.2, 1]
        )
        header_layout.add_widget(self.title_label)
        
        self.count_label = Label(
            text='0',
            font_size='14sp',
            size_hint_x=None,
            width=dp(30),
            color=[0.4, 0.4, 0.4, 1]
        )
        header_layout.add_widget(self.count_label)
        
        self.add_widget(header_layout)
        
        # Scrollable task container
        self.scroll = ScrollView()
        self.task_container = BoxLayout(
            orientation='vertical',
            spacing=dp(5),
            size_hint_y=None,
            padding=dp(2)
        )
        self.task_container.bind(minimum_height=self.task_container.setter('height'))
        
        self.scroll.add_widget(self.task_container)
        self.add_widget(self.scroll)
        
        # Add task button for first columns
        if column_name in ['Backlog', 'To Do']:
            add_btn = Button(
                text=f'+ Add to {column_name}',
                size_hint_y=None,
                height=dp(35),
                font_size='12sp',
                background_color=[0.2, 0.6, 0.9, 0.8]
            )
            add_btn.bind(on_press=self.add_task_to_column)
            self.add_widget(add_btn)
    
    def update_bg(self, *args):
        """Update background rectangle"""
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size
    
    def refresh_tasks(self):
        """Refresh tasks in this column"""
        self.task_container.clear_widgets()
        
        tasks = self.app.db.get_tasks(column=self.column_name, completed=False)
        
        for task in tasks:
            task_card = KanbanTaskCard(task, self.app)
            self.task_container.add_widget(task_card)
        
        # Update count
        self.count_label.text = str(len(tasks))
        self.title_label.text = f"{self.column_name} ({len(tasks)})"
    
    def add_task_to_column(self, instance):
        """Add new task to this column"""
        self.app.show_task_dialog(column=self.column_name)


class KanbanBoardScreen(Screen):
    """Main Kanban board screen"""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'kanban'
        
        layout = BoxLayout(orientation='vertical')
        
        # Action bar
        action_bar = ActionBar(pos_hint={'top': 1}, size_hint_y=None, height=dp(50))
        action_view = ActionView()
        action_previous = ActionPrevious(title='Kanban Board', with_previous=False)
        action_view.add_widget(action_previous)
        
        # Add action buttons
        refresh_btn = ActionButton(text='Refresh')
        refresh_btn.bind(on_press=self.refresh_board)
        action_view.add_widget(refresh_btn)
        
        stats_btn = ActionButton(text='Stats')
        stats_btn.bind(on_press=self.show_stats)
        action_view.add_widget(stats_btn)
        
        action_bar.add_widget(action_view)
        layout.add_widget(action_bar)
        
        # Horizontal scroll for Kanban columns
        self.scroll = ScrollView(do_scroll_y=False, do_scroll_x=True)
        
        self.columns_layout = BoxLayout(
            orientation='horizontal',
            spacing=dp(10),
            size_hint_x=None,
            padding=dp(10)
        )
        self.columns_layout.bind(minimum_width=self.columns_layout.setter('width'))
        
        self.scroll.add_widget(self.columns_layout)
        layout.add_widget(self.scroll)
        
        self.add_widget(layout)
        
        # Create Kanban columns
        self.columns = {}
        self.create_kanban_columns()
    
    def create_kanban_columns(self):
        """Create Kanban columns"""
        app = App.get_running_app()
        column_names = app.db.get_kanban_columns()
        
        for column_name in column_names:
            column = KanbanColumn(column_name, app)
            column.size_hint_x = None
            column.width = dp(280)
            
            self.columns[column_name] = column
            self.columns_layout.add_widget(column)
    
    def on_enter(self):
        """Called when screen is entered"""
        self.refresh_board()
    
    def refresh_board(self, instance=None):
        """Refresh all Kanban columns"""
        for column in self.columns.values():
            column.refresh_tasks()
    
    def show_stats(self, instance):
        """Show productivity statistics"""
        app = App.get_running_app()
        stats = app.db.get_productivity_stats()
        
        content = BoxLayout(orientation='vertical', spacing=dp(10), padding=dp(10))
        
        # Statistics display
        stats_text = f"""
📊 Productivity Stats (30 days):

✅ Tasks Completed: {stats['total_tasks']}
⭐ Story Points: {stats['total_story_points']}
📅 Active Days: {stats['active_days']}
📈 Avg Tasks/Day: {stats['avg_tasks_per_day']:.1f}
🔥 Current Streak: {stats['current_streak']} days
        """.strip()
        
        stats_label = Label(
            text=stats_text,
            text_size=(dp(250), None),
            halign='left',
            font_size='14sp'
        )
        content.add_widget(stats_label)
        
        close_btn = Button(text='Close', size_hint_y=None, height=dp(40))
        close_btn.bind(on_press=lambda x: popup.dismiss())
        content.add_widget(close_btn)
        
        popup = Popup(
            title='Productivity Statistics',
            content=content,
            size_hint=(None, None),
            size=(dp(300), dp(350))
        )
        popup.open()


class ProductivityScreen(Screen):
    """Enhanced productivity tracking screen"""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'productivity'
        
        layout = BoxLayout(orientation='vertical')
        
        # Action bar
        action_bar = ActionBar(size_hint_y=None, height=dp(50))
        action_view = ActionView()
        action_view.add_widget(ActionPrevious(title='Productivity Tracker', with_previous=False))
        action_bar.add_widget(action_view)
        layout.add_widget(action_bar)
        
        # Main content
        self.main_layout = BoxLayout(orientation='vertical', spacing=dp(15), padding=dp(15))
        
        # Daily stats card
        self.create_daily_stats_card()
        
        # Weekly progress
        self.create_weekly_progress()
        
        # GitHub-style contribution grid
        self.create_contribution_grid()
        
        scroll = ScrollView()
        scroll.add_widget(self.main_layout)
        layout.add_widget(scroll)
        
        self.add_widget(layout)
    
    def create_daily_stats_card(self):
        """Create daily statistics card"""
        card = BoxLayout(
            orientation='vertical',
            size_hint_y=None,
            height=dp(120),
            spacing=dp(5),
            padding=dp(15)
        )
        
        # Card background
        with card.canvas.before:
            Color(0.2, 0.6, 0.9, 0.2)
            self.daily_bg = RoundedRectangle(radius=[12,])
        
        card.bind(pos=lambda *args: setattr(self.daily_bg, 'pos', card.pos))
        card.bind(size=lambda *args: setattr(self.daily_bg, 'size', card.size))
        
        # Today's stats
        today_header = Label(
            text='Today\'s Progress',
            font_size='18sp',
            bold=True,
            size_hint_y=None,
            height=dp(30),
            color=[0.2, 0.2, 0.2, 1]
        )
        card.add_widget(today_header)
        
        # Stats layout
        stats_layout = BoxLayout(orientation='horizontal', spacing=dp(20))
        
        # Get today's stats
        app = App.get_running_app()
        today_stats = self.get_today_stats()
        
        # Tasks completed today
        tasks_box = BoxLayout(orientation='vertical', spacing=dp(2))
        tasks_number = Label(
            text=str(today_stats['tasks']),
            font_size='24sp',
            bold=True,
            color=[0.2, 0.6, 0.9, 1]
        )
        tasks_label = Label(
            text='Tasks Done',
            font_size='12sp',
            color=[0.5, 0.5, 0.5, 1]
        )
        tasks_box.add_widget(tasks_number)
        tasks_box.add_widget(tasks_label)
        stats_layout.add_widget(tasks_box)
        
        # Story points
        points_box = BoxLayout(orientation='vertical', spacing=dp(2))
        points_number = Label(
            text=str(today_stats['story_points']),
            font_size='24sp',
            bold=True,
            color=[0.9, 0.6, 0.2, 1]
        )
        points_label = Label(
            text='Story Points',
            font_size='12sp',
            color=[0.5, 0.5, 0.5, 1]
        )
        points_box.add_widget(points_number)
        points_box.add_widget(points_label)
        stats_layout.add_widget(points_box)
        
        # Current streak
        streak_box = BoxLayout(orientation='vertical', spacing=dp(2))
        streak_number = Label(
            text=str(today_stats['streak']),
            font_size='24sp',
            bold=True,
            color=[0.2, 0.8, 0.3, 1]
        )
        streak_label = Label(
            text='Day Streak',
            font_size='12sp',
            color=[0.5, 0.5, 0.5, 1]
        )
        streak_box.add_widget(streak_number)
        streak_box.add_widget(streak_label)
        stats_layout.add_widget(streak_box)
        
        card.add_widget(stats_layout)
        self.main_layout.add_widget(card)
    
    def create_weekly_progress(self):
        """Create weekly progress visualization"""
        card = BoxLayout(
            orientation='vertical',
            size_hint_y=None,
            height=dp(180),
            spacing=dp(10),
            padding=dp(15)
        )
        
        # Card background
        with card.canvas.before:
            Color(0.3, 0.7, 0.3, 0.2)
            weekly_bg = RoundedRectangle(radius=[12,])
        
        card.bind(pos=lambda *args: setattr(weekly_bg, 'pos', card.pos))
        card.bind(size=lambda *args: setattr(weekly_bg, 'size', card.size))
        
        # Header
        header = Label(
            text='Weekly Progress',
            font_size='18sp',
            bold=True,
            size_hint_y=None,
            height=dp(30),
            color=[0.2, 0.2, 0.2, 1]
        )
        card.add_widget(header)
        
        # Progress bars for each day
        days_layout = BoxLayout(orientation='vertical', spacing=dp(8))
        
        weekly_data = self.get_weekly_data()
        for day_data in weekly_data:
            day_layout = BoxLayout(orientation='horizontal', spacing=dp(10), 
                                 size_hint_y=None, height=dp(20))
            
            # Day label
            day_label = Label(
                text=day_data['day'],
                font_size='12sp',
                size_hint_x=None,
                width=dp(40),
                color=[0.3, 0.3, 0.3, 1]
            )
            day_layout.add_widget(day_label)
            
            # Progress bar
            progress = ProgressBar(
                max=10,  # Max tasks per day
                value=day_data['tasks'],
                size_hint_y=None,
                height=dp(15)
            )
            day_layout.add_widget(progress)
            
            # Count label
            count_label = Label(
                text=str(day_data['tasks']),
                font_size='12sp',
                size_hint_x=None,
                width=dp(25),
                color=[0.4, 0.4, 0.4, 1]
            )
            day_layout.add_widget(count_label)
            
            days_layout.add_widget(day_layout)
        
        card.add_widget(days_layout)
        self.main_layout.add_widget(card)
    
    def create_contribution_grid(self):
        """Create GitHub-style contribution grid"""
        card = BoxLayout(
            orientation='vertical',
            size_hint_y=None,
            height=dp(200),
            spacing=dp(10),
            padding=dp(15)
        )
        
        # Card background
        with card.canvas.before:
            Color(0.7, 0.4, 0.7, 0.2)
            contrib_bg = RoundedRectangle(radius=[12,])
        
        card.bind(pos=lambda *args: setattr(contrib_bg, 'pos', card.pos))
        card.bind(size=lambda *args: setattr(contrib_bg, 'size', card.size))
        
        # Header
        header = Label(
            text='Contribution Graph (Last 52 weeks)',
            font_size='16sp',
            bold=True,
            size_hint_y=None,
            height=dp(30),
            color=[0.2, 0.2, 0.2, 1]
        )
        card.add_widget(header)
        
        # Contribution grid
        grid_scroll = ScrollView(do_scroll_y=False, do_scroll_x=True)
        grid_layout = GridLayout(
            cols=53,  # 52 weeks + 1 for spacing
            rows=7,   # 7 days
            spacing=dp(2),
            size_hint_x=None,
            size_hint_y=None,
            height=dp(120)
        )
        
        # Generate contribution data for last 52 weeks
        contrib_data = self.get_contribution_data()
        
        # Contribution colors based on activity level
        contrib_colors = {
            0: [0.9, 0.9, 0.9, 0.3],  # No activity
            1: [0.8, 0.9, 0.8, 0.8],  # Low activity
            2: [0.6, 0.8, 0.6, 0.9],  # Medium activity
            3: [0.4, 0.7, 0.4, 1.0],  # High activity
            4: [0.2, 0.6, 0.2, 1.0]   # Very high activity
        }
        
        for week in range(53):
            for day in range(7):
                if week < len(contrib_data):
                    activity_level = min(contrib_data[week][day], 4)
                else:
                    activity_level = 0
                
                # Create contribution square
                square = Label(
                    text='',
                    size_hint=(None, None),
                    size=(dp(12), dp(12))
                )
                
                with square.canvas.before:
                    Color(*contrib_colors[activity_level])
                    RoundedRectangle(
                        pos=square.pos,
                        size=square.size,
                        radius=[2,]
                    )
                
                grid_layout.add_widget(square)
        
        grid_layout.width = grid_layout.cols * (dp(12) + dp(2))
        grid_scroll.add_widget(grid_layout)
        card.add_widget(grid_scroll)
        
        # Legend
        legend_layout = BoxLayout(orientation='horizontal', spacing=dp(5), 
                                size_hint_y=None, height=dp(20))
        legend_layout.add_widget(Label(text='Less', font_size='10sp', 
                                     size_hint_x=None, width=dp(30)))
        
        for level in range(5):
            legend_square = Label(text='', size_hint=(None, None), size=(dp(10), dp(10)))
            with legend_square.canvas.before:
                Color(*contrib_colors[level])
                RoundedRectangle(pos=legend_square.pos, size=legend_square.size, radius=[1,])
            legend_layout.add_widget(legend_square)
        
        legend_layout.add_widget(Label(text='More', font_size='10sp', 
                                     size_hint_x=None, width=dp(30)))
        
        card.add_widget(legend_layout)
        self.main_layout.add_widget(card)
    
    def get_today_stats(self):
        """Get today's productivity statistics"""
        app = App.get_running_app()
        today = date.today().isoformat()
        
        # Get today's completed tasks
        tasks = app.db.get_tasks(completed=True)
        today_tasks = [t for t in tasks if t['updated_at'].startswith(today)]
        
        story_points = sum(t.get('story_points', 1) for t in today_tasks)
        streak = app.db.calculate_current_streak()
        
        return {
            'tasks': len(today_tasks),
            'story_points': story_points,
            'streak': streak
        }
    
    def get_weekly_data(self):
        """Get weekly productivity data"""
        app = App.get_running_app()
        weekly_data = []
        
        today = date.today()
        days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
        
        for i in range(7):
            day_date = today - timedelta(days=i)
            day_tasks = app.db.get_tasks(completed=True)
            day_tasks = [t for t in day_tasks if t['updated_at'].startswith(day_date.isoformat())]
            
            weekly_data.append({
                'day': days[(today.weekday() - i) % 7],
                'tasks': len(day_tasks),
                'date': day_date
            })
        
        return list(reversed(weekly_data))
    
    def get_contribution_data(self):
        """Get contribution data for last 52 weeks"""
        # Simplified contribution data generation
        # In a real app, this would come from actual productivity metrics
        import random
        
        contrib_data = []
        for week in range(52):
            week_data = []
            for day in range(7):
                # Random activity level for demo
                activity = random.randint(0, 4)
                week_data.append(activity)
            contrib_data.append(week_data)
        
        return contrib_data
    
    def on_enter(self):
        """Refresh data when entering screen"""
        # Refresh all components
        self.main_layout.clear_widgets()
        self.create_daily_stats_card()
        self.create_weekly_progress()
        self.create_contribution_grid()


class GitHubScreen(Screen):
    """GitHub integration and tracking screen"""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'github'
        
        layout = BoxLayout(orientation='vertical')
        
        # Action bar
        action_bar = ActionBar(size_hint_y=None, height=dp(50))
        action_view = ActionView()
        action_view.add_widget(ActionPrevious(title='GitHub Tracker', with_previous=False))
        
        sync_btn = ActionButton(text='Sync')
        sync_btn.bind(on_press=self.sync_github_data)
        action_view.add_widget(sync_btn)
        
        action_bar.add_widget(action_view)
        layout.add_widget(action_bar)
        
        # Main content
        main_layout = BoxLayout(orientation='vertical', spacing=dp(15), padding=dp(15))
        
        # GitHub username input
        self.create_username_section(main_layout)
        
        # GitHub stats display
        self.create_github_stats(main_layout)
        
        # Recent activity
        self.create_recent_activity(main_layout)
        
        scroll = ScrollView()
        scroll.add_widget(main_layout)
        layout.add_widget(scroll)
        
        self.add_widget(layout)
    
    def create_username_section(self, parent):
        """Create GitHub username configuration section"""
        section = BoxLayout(
            orientation='vertical',
            size_hint_y=None,
            height=dp(100),
            spacing=dp(10),
            padding=dp(15)
        )
        
        # Background
        with section.canvas.before:
            Color(0.9, 0.6, 0.2, 0.2)
            username_bg = RoundedRectangle(radius=[12,])
        
        section.bind(pos=lambda *args: setattr(username_bg, 'pos', section.pos))
        section.bind(size=lambda *args: setattr(username_bg, 'size', section.size))
        
        # Header
        header = Label(
            text='GitHub Configuration',
            font_size='16sp',
            bold=True,
            size_hint_y=None,
            height=dp(25),
            color=[0.2, 0.2, 0.2, 1]
        )
        section.add_widget(header)
        
        # Username input
        input_layout = BoxLayout(orientation='horizontal', spacing=dp(10))
        
        input_layout.add_widget(Label(text='Username:', size_hint_x=None, width=dp(80)))
        
        self.username_input = TextInput(
            multiline=False,
            hint_text='Enter your GitHub username',
            size_hint_y=None,
            height=dp(35)
        )
        input_layout.add_widget(self.username_input)
        
        save_btn = Button(
            text='Save',
            size_hint_x=None,
            width=dp(60),
            size_hint_y=None,
            height=dp(35)
        )
        save_btn.bind(on_press=self.save_username)
        input_layout.add_widget(save_btn)
        
        section.add_widget(input_layout)
        parent.add_widget(section)
        
        # Load saved username
        self.load_username()
    
    def create_github_stats(self, parent):
        """Create GitHub statistics display"""
        section = BoxLayout(
            orientation='vertical',
            size_hint_y=None,
            height=dp(150),
            spacing=dp(10),
            padding=dp(15)
        )
        
        # Background
        with section.canvas.before:
            Color(0.3, 0.8, 0.3, 0.2)
            stats_bg = RoundedRectangle(radius=[12,])
        
        section.bind(pos=lambda *args: setattr(stats_bg, 'pos', section.pos))
        section.bind(size=lambda *args: setattr(stats_bg, 'size', section.size))
        
        # Header
        header = Label(
            text='GitHub Statistics',
            font_size='16sp',
            bold=True,
            size_hint_y=None,
            height=dp(25),
            color=[0.2, 0.2, 0.2, 1]
        )
        section.add_widget(header)
        
        # Stats grid
        self.stats_layout = GridLayout(
            cols=3,
            spacing=dp(15),
            size_hint_y=None,
            height=dp(100)
        )
        
        # Initialize with placeholder stats
        self.update_github_stats({
            'commits': 0,
            'pull_requests': 0,
            'issues': 0,
            'repositories': 0,
            'followers': 0,
            'following': 0
        })
        
        section.add_widget(self.stats_layout)
        parent.add_widget(section)
    
    def create_recent_activity(self, parent):
        """Create recent GitHub activity display"""
        section = BoxLayout(
            orientation='vertical',
            size_hint_y=None,
            height=dp(200),
            spacing=dp(10),
            padding=dp(15)
        )
        
        # Background
        with section.canvas.before:
            Color(0.7, 0.4, 0.7, 0.2)
            activity_bg = RoundedRectangle(radius=[12,])
        
        section.bind(pos=lambda *args: setattr(activity_bg, 'pos', section.pos))
        section.bind(size=lambda *args: setattr(activity_bg, 'size', section.size))
        
        # Header
        header = Label(
            text='Recent Activity',
            font_size='16sp',
            bold=True,
            size_hint_y=None,
            height=dp(25),
            color=[0.2, 0.2, 0.2, 1]
        )
        section.add_widget(header)
        
        # Activity list
        activity_scroll = ScrollView()
        self.activity_layout = BoxLayout(
            orientation='vertical',
            spacing=dp(5),
            size_hint_y=None
        )
        self.activity_layout.bind(minimum_height=self.activity_layout.setter('height'))
        
        activity_scroll.add_widget(self.activity_layout)
        section.add_widget(activity_scroll)
        parent.add_widget(section)
        
        # Add placeholder activity
        self.add_activity_item("No recent activity", "Connect your GitHub account to see activity")
    
    def load_username(self):
        """Load saved GitHub username"""
        try:
            store = JsonStore('github_config.json')
            if store.exists('username'):
                self.username_input.text = store.get('username')['value']
        except:
            pass
    
    def save_username(self, instance):
        """Save GitHub username"""
        username = self.username_input.text.strip()
        if username:
            try:
                store = JsonStore('github_config.json')
                store.put('username', value=username)
                
                if NOTIFICATIONS_AVAILABLE:
                    notification.notify(
                        title="GitHub Username Saved",
                        message=f"Saved username: {username}",
                        timeout=2
                    )
            except Exception as e:
                print(f"Error saving username: {e}")
    
    def sync_github_data(self, instance):
        """Sync GitHub data for the configured username"""
        username = self.username_input.text.strip()
        if not username:
            self.show_error("Please enter a GitHub username first")
            return
        
        try:
            # Fetch GitHub user data
            user_url = f"https://api.github.com/users/{username}"
            response = requests.get(user_url, timeout=10)
            
            if response.status_code == 200:
                user_data = response.json()
                
                # Fetch user events
                events_url = f"https://api.github.com/users/{username}/events"
                events_response = requests.get(events_url, timeout=10)
                events_data = events_response.json() if events_response.status_code == 200 else []
                
                # Update UI with fetched data
                stats = {
                    'repositories': user_data.get('public_repos', 0),
                    'followers': user_data.get('followers', 0),
                    'following': user_data.get('following', 0),
                    'commits': len([e for e in events_data if e.get('type') == 'PushEvent']),
                    'pull_requests': len([e for e in events_data if e.get('type') == 'PullRequestEvent']),
                    'issues': len([e for e in events_data if e.get('type') == 'IssuesEvent'])
                }
                
                self.update_github_stats(stats)
                self.update_recent_activity(events_data[:10])  # Show last 10 events
                
                if NOTIFICATIONS_AVAILABLE:
                    notification.notify(
                        title="GitHub Sync Complete",
                        message=f"Updated data for {username}",
                        timeout=2
                    )
                    
            else:
                self.show_error(f"User '{username}' not found")
                
        except requests.RequestException:
            self.show_error("Network error - check your internet connection")
        except Exception as e:
            self.show_error(f"Error syncing GitHub data: {str(e)}")
    
    def update_github_stats(self, stats):
        """Update GitHub statistics display"""
        self.stats_layout.clear_widgets()
        
        stat_items = [
            ('Repositories', stats.get('repositories', 0), [0.3, 0.7, 0.9, 1]),
            ('Followers', stats.get('followers', 0), [0.9, 0.6, 0.3, 1]),
            ('Following', stats.get('following', 0), [0.6, 0.9, 0.3, 1]),
            ('Commits', stats.get('commits', 0), [0.9, 0.3, 0.6, 1]),
            ('Pull Requests', stats.get('pull_requests', 0), [0.7, 0.5, 0.9, 1]),
            ('Issues', stats.get('issues', 0), [0.5, 0.8, 0.7, 1])
        ]
        
        for label, value, color in stat_items:
            stat_box = BoxLayout(orientation='vertical', spacing=dp(2))
            
            value_label = Label(
                text=str(value),
                font_size='20sp',
                bold=True,
                color=color,
                size_hint_y=None,
                height=dp(25)
            )
            
            name_label = Label(
                text=label,
                font_size='11sp',
                color=[0.4, 0.4, 0.4, 1],
                text_size=(dp(80), None),
                halign='center'
            )
            
            stat_box.add_widget(value_label)
            stat_box.add_widget(name_label)
            self.stats_layout.add_widget(stat_box)
    
    def update_recent_activity(self, events):
        """Update recent GitHub activity display"""
        self.activity_layout.clear_widgets()
        
        if not events:
            self.add_activity_item("No recent activity", "No GitHub activity found")
            return
        
        for event in events:
            event_type = event.get('type', 'Unknown')
            repo_name = event.get('repo', {}).get('name', 'Unknown')
            created_at = event.get('created_at', '')
            
            # Format date
            if created_at:
                try:
                    dt = datetime.strptime(created_at, '%Y-%m-%dT%H:%M:%SZ')
                    formatted_date = dt.strftime('%m/%d %H:%M')
                except:
                    formatted_date = created_at[:10]
            else:
                formatted_date = 'Unknown date'
            
            # Create activity description
            if event_type == 'PushEvent':
                description = f"Pushed to {repo_name}"
            elif event_type == 'PullRequestEvent':
                action = event.get('payload', {}).get('action', 'opened')
                description = f"Pull request {action} in {repo_name}"
            elif event_type == 'IssuesEvent':
                action = event.get('payload', {}).get('action', 'opened')
                description = f"Issue {action} in {repo_name}"
            elif event_type == 'ForkEvent':
                description = f"Forked {repo_name}"
            elif event_type == 'CreateEvent':
                ref_type = event.get('payload', {}).get('ref_type', 'repository')
                description = f"Created {ref_type} in {repo_name}"
            else:
                description = f"{event_type} in {repo_name}"
            
            self.add_activity_item(description, formatted_date)
    
    def add_activity_item(self, title, subtitle):
        """Add an activity item to the list"""
        item = BoxLayout(
            orientation='horizontal',
            size_hint_y=None,
            height=dp(40),
            spacing=dp(10),
            padding=(dp(5), dp(2))
        )
        
        # Activity info
        info_layout = BoxLayout(orientation='vertical', spacing=dp(2))
        
        title_label = Label(
            text=title,
            font_size='13sp',
            color=[0.2, 0.2, 0.2, 1],
            halign='left',
            text_size=(dp(200), None)
        )
        
        subtitle_label = Label(
            text=subtitle,
            font_size='11sp',
            color=[0.5, 0.5, 0.5, 1],
            halign='left',
            text_size=(dp(200), None)
        )
        
        info_layout.add_widget(title_label)
        info_layout.add_widget(subtitle_label)
        item.add_widget(info_layout)
        
        self.activity_layout.add_widget(item)
    
    def show_error(self, message):
        """Show error popup"""
        content = BoxLayout(orientation='vertical', spacing=dp(10))
        content.add_widget(Label(text=message, text_size=(dp(250), None)))
        
        close_btn = Button(text='OK', size_hint_y=None, height=dp(40))
        close_btn.bind(on_press=lambda x: popup.dismiss())
        content.add_widget(close_btn)
        
        popup = Popup(
            title='Error',
            content=content,
            size_hint=(None, None),
            size=(dp(300), dp(150))
        )
        popup.open()


class TaskDialog(Popup):
    """Enhanced task creation/editing dialog"""
    
    def __init__(self, app_instance, task_data=None, column=None, **kwargs):
        self.app = app_instance
        self.task_data = task_data
        self.default_column = column or 'To Do'
        
        super().__init__(**kwargs)
        
        self.title = 'Edit Task' if task_data else 'Create New Task'
        self.size_hint = (None, None)
        self.size = (dp(350), dp(500))
        
        self.create_content()
    
    def create_content(self):
        """Create dialog content"""
        layout = BoxLayout(orientation='vertical', spacing=dp(10), padding=dp(10))
        
        # Title input
        layout.add_widget(Label(text='Title:', size_hint_y=None, height=dp(25), halign='left'))
        self.title_input = TextInput(
            multiline=False,
            size_hint_y=None,
            height=dp(35),
            text=self.task_data['title'] if self.task_data else ''
        )
        layout.add_widget(self.title_input)
        
        # Description input
        layout.add_widget(Label(text='Description:', size_hint_y=None, height=dp(25), halign='left'))
        self.description_input = TextInput(
            multiline=True,
            size_hint_y=None,
            height=dp(80),
            text=self.task_data['description'] if self.task_data else ''
        )
        layout.add_widget(self.description_input)
        
        # Category and Priority row
        row1 = BoxLayout(orientation='horizontal', spacing=dp(10), size_hint_y=None, height=dp(60))
        
        # Category
        cat_layout = BoxLayout(orientation='vertical')
        cat_layout.add_widget(Label(text='Category:', size_hint_y=None, height=dp(25)))
        self.category_spinner = Spinner(
            text=self.task_data['category'] if self.task_data else 'Personal',
            values=self.app.db.get_categories() + ['Personal', 'Work', 'Learning', 'Health'],
            size_hint_y=None,
            height=dp(35)
        )
        cat_layout.add_widget(self.category_spinner)
        row1.add_widget(cat_layout)
        
        # Priority
        pri_layout = BoxLayout(orientation='vertical')
        pri_layout.add_widget(Label(text='Priority:', size_hint_y=None, height=dp(25)))
        self.priority_spinner = Spinner(
            text=self.task_data['priority'] if self.task_data else 'Medium',
            values=['Critical', 'High', 'Medium', 'Low', 'Lowest'],
            size_hint_y=None,
            height=dp(35)
        )
        pri_layout.add_widget(self.priority_spinner)
        row1.add_widget(pri_layout)
        
        layout.add_widget(row1)
        
        # Column and Story Points row
        row2 = BoxLayout(orientation='horizontal', spacing=dp(10), size_hint_y=None, height=dp(60))
        
        # Column
        col_layout = BoxLayout(orientation='vertical')
        col_layout.add_widget(Label(text='Column:', size_hint_y=None, height=dp(25)))
        self.column_spinner = Spinner(
            text=self.task_data['column_name'] if self.task_data else self.default_column,
            values=self.app.db.get_kanban_columns(),
            size_hint_y=None,
            height=dp(35)
        )
        col_layout.add_widget(self.column_spinner)
        row2.add_widget(col_layout)
        
        # Story Points
        sp_layout = BoxLayout(orientation='vertical')
        sp_layout.add_widget(Label(text='Story Points:', size_hint_y=None, height=dp(25)))
        self.story_points_spinner = Spinner(
            text=str(self.task_data['story_points']) if self.task_data else '1',
            values=['1', '2', '3', '5', '8', '13', '21'],
            size_hint_y=None,
            height=dp(35)
        )
        sp_layout.add_widget(self.story_points_spinner)
        row2.add_widget(sp_layout)
        
        layout.add_widget(row2)
        
        # Due date and assignee row
        row3 = BoxLayout(orientation='horizontal', spacing=dp(10), size_hint_y=None, height=dp(60))
        
        # Due date
        date_layout = BoxLayout(orientation='vertical')
        date_layout.add_widget(Label(text='Due Date (YYYY-MM-DD):', size_hint_y=None, height=dp(25)))
        self.due_date_input = TextInput(
            multiline=False,
            size_hint_y=None,
            height=dp(35),
            text=self.task_data['due_date'] if self.task_data else '',
            hint_text='2024-12-31'
        )
        date_layout.add_widget(self.due_date_input)
        row3.add_widget(date_layout)
        
        # Assignee
        assignee_layout = BoxLayout(orientation='vertical')
        assignee_layout.add_widget(Label(text='Assignee:', size_hint_y=None, height=dp(25)))
        self.assignee_input = TextInput(
            multiline=False,
            size_hint_y=None,
            height=dp(35),
            text=self.task_data['assignee'] if self.task_data else '',
            hint_text='@username'
        )
        assignee_layout.add_widget(self.assignee_input)
        row3.add_widget(assignee_layout)
        
        layout.add_widget(row3)
        
        # Labels
        layout.add_widget(Label(text='Labels (comma-separated):', size_hint_y=None, height=dp(25), halign='left'))
        self.labels_input = TextInput(
            multiline=False,
            size_hint_y=None,
            height=dp(35),
            text=self.task_data['labels'] if self.task_data else '',
            hint_text='bug, feature, urgent'
        )
        layout.add_widget(self.labels_input)
        
        # Buttons
        btn_layout = BoxLayout(orientation='horizontal', spacing=dp(10), size_hint_y=None, height=dp(40))
        
        cancel_btn = Button(text='Cancel')
        cancel_btn.bind(on_press=self.dismiss)
        btn_layout.add_widget(cancel_btn)
        
        save_btn = Button(
            text='Update' if self.task_data else 'Create',
            background_color=[0.2, 0.6, 0.9, 1]
        )
        save_btn.bind(on_press=self.save_task)
        btn_layout.add_widget(save_btn)
        
        layout.add_widget(btn_layout)
        
        self.content = layout
    
    def save_task(self, instance):
        """Save the task"""
        title = self.title_input.text.strip()
        if not title:
            self.show_error("Title is required")
            return
        
        task_data = {
            'title': title,
            'description': self.description_input.text.strip(),
            'category': self.category_spinner.text,
            'priority': self.priority_spinner.text,
            'due_date': self.due_date_input.text.strip(),
            'column': self.column_spinner.text,
            'story_points': int(self.story_points_spinner.text),
            'labels': self.labels_input.text.strip(),
            'assignee': self.assignee_input.text.strip()
        }
        
        try:
            if self.task_data:
                # Update existing task
                self.app.db.update_task(
                    self.task_data['id'],
                    title=task_data['title'],
                    description=task_data['description'],
                    category=task_data['category'],
                    priority=task_data['priority'],
                    due_date=task_data['due_date'],
                    column_name=task_data['column'],
                    story_points=task_data['story_points'],
                    labels=task_data['labels'],
                    assignee=task_data['assignee']
                )
                message = f"Updated task: {title}"
            else:
                # Create new task
                self.app.db.add_task(
                    title=task_data['title'],
                    description=task_data['description'],
                    category=task_data['category'],
                    priority=task_data['priority'],
                    due_date=task_data['due_date'],
                    column=task_data['column'],
                    story_points=task_data['story_points'],
                    labels=task_data['labels'],
                    assignee=task_data['assignee']
                )
                message = f"Created task: {title}"
            
            # Refresh the Kanban board
            self.app.refresh_kanban_board()
            
            if NOTIFICATIONS_AVAILABLE:
                notification.notify(
                    title="Task Saved",
                    message=message,
                    timeout=2
                )
            
            self.dismiss()
            
        except Exception as e:
            self.show_error(f"Error saving task: {str(e)}")
    
    def show_error(self, message):
        """Show error message"""
        content = BoxLayout(orientation='vertical', spacing=dp(10))
        content.add_widget(Label(text=message))
        
        ok_btn = Button(text='OK', size_hint_y=None, height=dp(40))
        ok_btn.bind(on_press=lambda x: error_popup.dismiss())
        content.add_widget(ok_btn)
        
        error_popup = Popup(
            title='Error',
            content=content,
            size_hint=(None, None),
            size=(dp(250), dp(150))
        )
        error_popup.open()


class SettingsScreen(Screen):
    """Settings and configuration screen"""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'settings'
        
        layout = BoxLayout(orientation='vertical')
        
        # Action bar
        action_bar = ActionBar(size_hint_y=None, height=dp(50))
        action_view = ActionView()
        action_view.add_widget(ActionPrevious(title='Settings', with_previous=False))
        action_bar.add_widget(action_view)
        layout.add_widget(action_bar)
        
        # Main content
        main_layout = BoxLayout(orientation='vertical', spacing=dp(15), padding=dp(15))
        
        # Data management section
        self.create_data_section(main_layout)
        
        # Notification settings
        self.create_notification_section(main_layout)
        
        # Theme settings
        self.create_theme_section(main_layout)
        
        # About section
        self.create_about_section(main_layout)
        
        scroll = ScrollView()
        scroll.add_widget(main_layout)
        layout.add_widget(scroll)
        
        self.add_widget(layout)
    
    def create_data_section(self, parent):
        """Create data management section"""
        section = BoxLayout(
            orientation='vertical',
            size_hint_y=None,
            height=dp(180),
            spacing=dp(10),
            padding=dp(15)
        )
        
        # Background
        with section.canvas.before:
            Color(0.3, 0.6, 0.9, 0.2)
            data_bg = RoundedRectangle(radius=[12,])
        
        section.bind(pos=lambda *args: setattr(data_bg, 'pos', section.pos))
        section.bind(size=lambda *args: setattr(data_bg, 'size', section.size))
        
        # Header
        header = Label(
            text='Data Management',
            font_size='18sp',
            bold=True,
            size_hint_y=None,
            height=dp(30),
            color=[0.2, 0.2, 0.2, 1]
        )
        section.add_widget(header)
        
        # Export buttons
        btn_layout = BoxLayout(orientation='vertical', spacing=dp(8))
        
        export_json_btn = Button(
            text='Export Data to JSON',
            size_hint_y=None,
            height=dp(40),
            background_color=[0.2, 0.8, 0.3, 1]
        )
        export_json_btn.bind(on_press=self.export_json)
        btn_layout.add_widget(export_json_btn)
        
        export_csv_btn = Button(
            text='Export Tasks to CSV',
            size_hint_y=None,
            height=dp(40),
            background_color=[0.2, 0.6, 0.8, 1]
        )
        export_csv_btn.bind(on_press=self.export_csv)
        btn_layout.add_widget(export_csv_btn)
        
        clear_data_btn = Button(
            text='Clear All Data',
            size_hint_y=None,
            height=dp(40),
            background_color=[0.9, 0.3, 0.3, 1]
        )
        clear_data_btn.bind(on_press=self.confirm_clear_data)
        btn_layout.add_widget(clear_data_btn)
        
        section.add_widget(btn_layout)
        parent.add_widget(section)
    
    def create_notification_section(self, parent):
        """Create notification settings section"""
        section = BoxLayout(
            orientation='vertical',
            size_hint_y=None,
            height=dp(120),
            spacing=dp(10),
            padding=dp(15)
        )
        
        # Background
        with section.canvas.before:
            Color(0.9, 0.6, 0.2, 0.2)
            notif_bg = RoundedRectangle(radius=[12,])
        
        section.bind(pos=lambda *args: setattr(notif_bg, 'pos', section.pos))
        section.bind(size=lambda *args: setattr(notif_bg, 'size', section.size))
        
        # Header
        header = Label(
            text='Notifications',
            font_size='18sp',
            bold=True,
            size_hint_y=None,
            height=dp(30),
            color=[0.2, 0.2, 0.2, 1]
        )
        section.add_widget(header)
        
        # Notification options
        notif_layout = BoxLayout(orientation='vertical', spacing=dp(5))
        
        # Task reminders
        reminder_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(35))
        reminder_layout.add_widget(Label(text='Task Due Date Reminders:'))
        
        self.reminder_checkbox = CheckBox(active=True, size_hint_x=None, width=dp(40))
        reminder_layout.add_widget(self.reminder_checkbox)
        notif_layout.add_widget(reminder_layout)
        
        # Productivity notifications
        prod_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(35))
        prod_layout.add_widget(Label(text='Daily Productivity Summary:'))
        
        self.productivity_checkbox = CheckBox(active=True, size_hint_x=None, width=dp(40))
        prod_layout.add_widget(self.productivity_checkbox)
        notif_layout.add_widget(prod_layout)
        
        section.add_widget(notif_layout)
        parent.add_widget(section)
    
    def create_theme_section(self, parent):
        """Create theme settings section"""
        section = BoxLayout(
            orientation='vertical',
            size_hint_y=None,
            height=dp(100),
            spacing=dp(10),
            padding=dp(15)
        )
        
        # Background
        with section.canvas.before:
            Color(0.7, 0.4, 0.7, 0.2)
            theme_bg = RoundedRectangle(radius=[12,])
        
        section.bind(pos=lambda *args: setattr(theme_bg, 'pos', section.pos))
        section.bind(size=lambda *args: setattr(theme_bg, 'size', section.size))
        
        # Header
        header = Label(
            text='Appearance',
            font_size='18sp',
            bold=True,
            size_hint_y=None,
            height=dp(30),
            color=[0.2, 0.2, 0.2, 1]
        )
        section.add_widget(header)
        
        # Theme selector
        theme_layout = BoxLayout(orientation='horizontal', spacing=dp(10))
        theme_layout.add_widget(Label(text='Theme:', size_hint_x=None, width=dp(60)))
        
        self.theme_spinner = Spinner(
            text='Light',
            values=['Light', 'Dark', 'Auto'],
            size_hint_y=None,
            height=dp(35)
        )
        theme_layout.add_widget(self.theme_spinner)
        
        section.add_widget(theme_layout)
        parent.add_widget(section)
    
    def create_about_section(self, parent):
        """Create about section"""
        section = BoxLayout(
            orientation='vertical',
            size_hint_y=None,
            height=dp(150),
            spacing=dp(10),
            padding=dp(15)
        )
        
        # Background
        with section.canvas.before:
            Color(0.5, 0.8, 0.5, 0.2)
            about_bg = RoundedRectangle(radius=[12,])
        
        section.bind(pos=lambda *args: setattr(about_bg, 'pos', section.pos))
        section.bind(size=lambda *args: setattr(about_bg, 'size', section.size))
        
        # Header
        header = Label(
            text='About',
            font_size='18sp',
            bold=True,
            size_hint_y=None,
            height=dp(30),
            color=[0.2, 0.2, 0.2, 1]
        )
        section.add_widget(header)
        
        # About text
        about_text = """
Kanban Task Manager v1.0

A comprehensive productivity app with:
• Kanban board for task management
• GitHub integration and tracking
• Productivity analytics
• Cross-platform support

Built with Python and Kivy
        """.strip()
        
        about_label = Label(
            text=about_text,
            text_size=(dp(300), None),
            halign='left',
            font_size='12sp',
            color=[0.3, 0.3, 0.3, 1]
        )
        section.add_widget(about_label)
        
        parent.add_widget(section)
    
    def export_json(self, instance):
        """Export data to JSON"""
        app = App.get_running_app()
        try:
            filename = f"kanban_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            app.db.export_to_json(filename)
            self.show_success(f"Data exported to {filename}")
        except Exception as e:
            self.show_error(f"Export failed: {str(e)}")
    
    def export_csv(self, instance):
        """Export tasks to CSV"""
        app = App.get_running_app()
        try:
            filename = f"tasks_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            app.db.export_to_csv(filename)
            self.show_success(f"Tasks exported to {filename}")
        except Exception as e:
            self.show_error(f"Export failed: {str(e)}")
    
    def confirm_clear_data(self, instance):
        """Confirm data clearing"""
        content = BoxLayout(orientation='vertical', spacing=dp(10))
        
        warning_text = "This will permanently delete all tasks and data.\nThis action cannot be undone!"
        content.add_widget(Label(
            text=warning_text,
            text_size=(dp(250), None),
            halign='center'
        ))
        
        btn_layout = BoxLayout(orientation='horizontal')
        cancel_btn = Button(text='Cancel')
        clear_btn = Button(text='Clear All Data', background_color=[0.9, 0.3, 0.3, 1])
        
        cancel_btn.bind(on_press=lambda x: popup.dismiss())
        clear_btn.bind(on_press=self.clear_all_data)
        
        btn_layout.add_widget(cancel_btn)
        btn_layout.add_widget(clear_btn)
        content.add_widget(btn_layout)
        
        popup = Popup(
            title='Confirm Clear Data',
            content=content,
            size_hint=(None, None),
            size=(dp(300), dp(180))
        )
        
        # Store popup reference for clear_all_data method
        self.clear_popup = popup
        popup.open()
    
    def clear_all_data(self, instance):
        """Clear all application data"""
        app = App.get_running_app()
        try:
            # Clear database
            conn = sqlite3.connect(app.db.db_path)
            cursor = conn.cursor()
            cursor.execute("DELETE FROM tasks")
            cursor.execute("DELETE FROM productivity_metrics")
            cursor.execute("DELETE FROM github_activity")
            conn.commit()
            conn.close()
            
            self.clear_popup.dismiss()
            self.show_success("All data has been cleared")
            
            # Refresh the app
            app.refresh_kanban_board()
            
        except Exception as e:
            self.show_error(f"Failed to clear data: {str(e)}")
    
    def show_success(self, message):
        """Show success message"""
        content = BoxLayout(orientation='vertical', spacing=dp(10))
        content.add_widget(Label(text=message, text_size=(dp(250), None)))
        
        ok_btn = Button(text='OK', size_hint_y=None, height=dp(40))
        ok_btn.bind(on_press=lambda x: popup.dismiss())
        content.add_widget(ok_btn)
        
        popup = Popup(
            title='Success',
            content=content,
            size_hint=(None, None),
            size=(dp(300), dp(150))
        )
        popup.open()
        
        if NOTIFICATIONS_AVAILABLE:
            notification.notify(
                title="Success",
                message=message,
                timeout=2
            )
    
    def show_error(self, message):
        """Show error message"""
        content = BoxLayout(orientation='vertical', spacing=dp(10))
        content.add_widget(Label(text=message, text_size=(dp(250), None)))
        
        ok_btn = Button(text='OK', size_hint_y=None, height=dp(40))
        ok_btn.bind(on_press=lambda x: popup.dismiss())
        content.add_widget(ok_btn)
        
        popup = Popup(
            title='Error',
            content=content,
            size_hint=(None, None),
            size=(dp(300), dp(150))
        )
        popup.open()


class KanbanTaskManagerApp(App):
    """Main application class"""
    
    def build(self):
        """Build the application"""
        self.title = 'Kanban Task Manager'
        
        # Initialize database
        self.db = DatabaseManager()
        
        # Create screen manager
        self.screen_manager = ScreenManager(transition=SlideTransition())
        
        # Create screens
        self.kanban_screen = KanbanBoardScreen()
        self.productivity_screen = ProductivityScreen()
        self.github_screen = GitHubScreen()
        self.settings_screen = SettingsScreen()
        
        # Add screens to manager
        self.screen_manager.add_widget(self.kanban_screen)
        self.screen_manager.add_widget(self.productivity_screen)
        self.screen_manager.add_widget(self.github_screen)
        self.screen_manager.add_widget(self.settings_screen)
        
        # Create main layout with navigation
        main_layout = BoxLayout(orientation='vertical')
        
        # Add screen manager
        main_layout.add_widget(self.screen_manager)
        
        # Create navigation bar
        self.create_navigation_bar(main_layout)
        
        # Schedule periodic updates
        Clock.schedule_interval(self.update_periodic, 300)  # Update every 5 minutes
        
        return main_layout
    
    def create_navigation_bar(self, parent):
        """Create bottom navigation bar"""
        nav_bar = BoxLayout(
            orientation='horizontal',
            size_hint_y=None,
            height=dp(60),
            spacing=dp(2)
        )
        
        # Navigation buttons
        nav_buttons = [
            ('Kanban', 'kanban', [0.3, 0.6, 0.9, 1]),
            ('Stats', 'productivity', [0.9, 0.6, 0.2, 1]),
            ('GitHub', 'github', [0.6, 0.3, 0.9, 1]),
            ('Settings', 'settings', [0.7, 0.7, 0.7, 1])
        ]
        
        for label, screen_name, color in nav_buttons:
            btn = Button(
                text=label,
                font_size='14sp',
                background_color=color
            )
            btn.bind(on_press=lambda x, s=screen_name: self.switch_screen(s))
            nav_bar.add_widget(btn)
        
        parent.add_widget(nav_bar)
    
    def switch_screen(self, screen_name):
        """Switch to specified screen"""
        self.screen_manager.current = screen_name
    
    def show_task_dialog(self, task_data=None, column=None):
        """Show task creation/editing dialog"""
        dialog = TaskDialog(self, task_data, column)
        dialog.open()
    
    def refresh_kanban_board(self):
        """Refresh the Kanban board"""
        if hasattr(self, 'kanban_screen'):
            self.kanban_screen.refresh_board()
    
    def update_periodic(self, dt):
        """Periodic updates"""
        # Update productivity screen if it's current
        if self.screen_manager.current == 'productivity':
            self.productivity_screen.on_enter()
        
        # Check for due tasks and send notifications
        self.check_due_tasks()
    
    def check_due_tasks(self):
        """Check for tasks due today and send notifications"""
        if not NOTIFICATIONS_AVAILABLE:
            return
        
        today = date.today().isoformat()
        due_tasks = []
        
        all_tasks = self.db.get_tasks(completed=False)
        for task in all_tasks:
            if task['due_date'] == today:
                due_tasks.append(task)
        
        if due_tasks:
            count = len(due_tasks)
            message = f"{count} task{'s' if count > 1 else ''} due today"
            
            notification.notify(
                title="Tasks Due Today",
                message=message,
                timeout=5
            )
    
    def on_start(self):
        """Called when app starts"""
        # Show welcome notification
        if NOTIFICATIONS_AVAILABLE:
            notification.notify(
                title="Kanban Task Manager",
                message="Welcome! Manage your tasks efficiently.",
                timeout=3
            )
    
    def on_pause(self):
        """Handle app pause (Android)"""
        return True
    
    def on_resume(self):
        """Handle app resume (Android)"""
        self.refresh_kanban_board()


if __name__ == '__main__':
    # Set window size for desktop testing
    from kivy.config import Config
    Config.set('graphics', 'width', '800')
    Config.set('graphics', 'height', '600')
    Config.set('graphics', 'minimum_width', '400')
    Config.set('graphics', 'minimum_height', '300')
    
    # Run the application
    KanbanTaskManagerApp().run()
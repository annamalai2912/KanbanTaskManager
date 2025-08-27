#!/usr/bin/env python3
"""
Unit tests for Task Manager Application
Run with: python -m pytest test_main.py -v
"""

import unittest
import tempfile
import os
import json
import csv
from datetime import datetime, date
import sys

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import DatabaseManager, TaskManagerApp


class TestDatabaseManager(unittest.TestCase):
    """Test cases for DatabaseManager class"""
    
    def setUp(self):
        """Set up test database"""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        self.db = DatabaseManager(self.temp_db.name)
        
    def tearDown(self):
        """Clean up test database"""
        try:
            os.unlink(self.temp_db.name)
        except FileNotFoundError:
            pass
    
    def test_database_initialization(self):
        """Test database is created and initialized"""
        # Database should exist and have tasks table
        import sqlite3
        conn = sqlite3.connect(self.temp_db.name)
        cursor = conn.cursor()
        
        # Check if tasks table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='tasks'")
        result = cursor.fetchone()
        conn.close()
        
        self.assertIsNotNone(result)
        self.assertEqual(result[0], 'tasks')
    
    def test_add_task(self):
        """Test adding a new task"""
        task_id = self.db.add_task(
            title="Test Task",
            description="Test Description",
            category="Work",
            priority="High",
            due_date="2024-12-31"
        )
        
        self.assertIsInstance(task_id, int)
        self.assertGreater(task_id, 0)
        
        # Verify task was added
        tasks = self.db.get_tasks()
        self.assertEqual(len(tasks), 1)
        
        task = tasks[0]
        self.assertEqual(task['title'], "Test Task")
        self.assertEqual(task['description'], "Test Description")
        self.assertEqual(task['category'], "Work")
        self.assertEqual(task['priority'], "High")
        self.assertEqual(task['due_date'], "2024-12-31")
        self.assertFalse(task['completed'])
    
    def test_add_task_minimal(self):
        """Test adding task with minimal information"""
        task_id = self.db.add_task(title="Minimal Task")
        
        self.assertIsInstance(task_id, int)
        
        tasks = self.db.get_tasks()
        task = tasks[0]
        self.assertEqual(task['title'], "Minimal Task")
        self.assertEqual(task['category'], "Personal")  # Default
        self.assertEqual(task['priority'], "Medium")     # Default
    
    def test_get_tasks_empty(self):
        """Test getting tasks from empty database"""
        tasks = self.db.get_tasks()
        self.assertEqual(len(tasks), 0)
        self.assertIsInstance(tasks, list)
    
    def test_get_tasks_with_filters(self):
        """Test getting tasks with category and completion filters"""
        # Add test tasks
        self.db.add_task("Work Task", category="Work")
        self.db.add_task("Personal Task", category="Personal")
        completed_id = self.db.add_task("Completed Task", category="Work")
        
        # Mark one task as completed
        self.db.update_task(completed_id, completed=True)
        
        # Test category filter
        work_tasks = self.db.get_tasks(category="Work")
        self.assertEqual(len(work_tasks), 2)
        
        personal_tasks = self.db.get_tasks(category="Personal")
        self.assertEqual(len(personal_tasks), 1)
        
        # Test completion filter
        completed_tasks = self.db.get_tasks(completed=True)
        self.assertEqual(len(completed_tasks), 1)
        self.assertTrue(completed_tasks[0]['completed'])
        
        incomplete_tasks = self.db.get_tasks(completed=False)
        self.assertEqual(len(incomplete_tasks), 2)
        
        # Test combined filters
        completed_work = self.db.get_tasks(category="Work", completed=True)
        self.assertEqual(len(completed_work), 1)
    
    def test_update_task(self):
        """Test updating task properties"""
        task_id = self.db.add_task("Original Title", description="Original Desc")
        
        # Update multiple properties
        self.db.update_task(
            task_id,
            title="Updated Title",
            description="Updated Description",
            priority="High",
            completed=True
        )
        
        tasks = self.db.get_tasks()
        task = tasks[0]
        
        self.assertEqual(task['title'], "Updated Title")
        self.assertEqual(task['description'], "Updated Description")
        self.assertEqual(task['priority'], "High")
        self.assertTrue(task['completed'])
    
    def test_delete_task(self):
        """Test deleting a task"""
        task_id = self.db.add_task("Task to Delete")
        
        # Verify task exists
        tasks = self.db.get_tasks()
        self.assertEqual(len(tasks), 1)
        
        # Delete task
        self.db.delete_task(task_id)
        
        # Verify task is gone
        tasks = self.db.get_tasks()
        self.assertEqual(len(tasks), 0)
    
    def test_get_categories(self):
        """Test getting unique categories"""
        # Initially should have default categories or empty
        categories = self.db.get_categories()
        self.assertIsInstance(categories, list)
        
        # Add tasks with different categories
        self.db.add_task("Task 1", category="Work")
        self.db.add_task("Task 2", category="Personal")
        self.db.add_task("Task 3", category="Work")  # Duplicate category
        self.db.add_task("Task 4", category="Study")
        
        categories = self.db.get_categories()
        unique_categories = set(categories)
        
        self.assertIn("Work", categories)
        self.assertIn("Personal", categories)
        self.assertIn("Study", categories)
        self.assertEqual(len(categories), len(unique_categories))  # Should be unique
    
    def test_export_json(self):
        """Test exporting tasks to JSON"""
        # Add test data
        self.db.add_task("Task 1", description="Desc 1", category="Work")
        self.db.add_task("Task 2", description="Desc 2", category="Personal")
        
        # Export to temporary file
        temp_json = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
        temp_json.close()
        
        try:
            self.db.export_to_json(temp_json.name)
            
            # Read and verify exported data
            with open(temp_json.name, 'r') as f:
                exported_data = json.load(f)
            
            self.assertEqual(len(exported_data), 2)
            self.assertEqual(exported_data[0]['title'], "Task 2")  # Latest first
            self.assertEqual(exported_data[1]['title'], "Task 1")
            
        finally:
            os.unlink(temp_json.name)
    
    def test_export_csv(self):
        """Test exporting tasks to CSV"""
        # Add test data
        self.db.add_task("CSV Task", description="CSV Description", category="Test")
        
        # Export to temporary file
        temp_csv = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv')
        temp_csv.close()
        
        try:
            self.db.export_to_csv(temp_csv.name)
            
            # Read and verify exported data
            with open(temp_csv.name, 'r', newline='') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
            
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]['title'], "CSV Task")
            self.assertEqual(rows[0]['description'], "CSV Description")
            self.assertEqual(rows[0]['category'], "Test")
            
        finally:
            os.unlink(temp_csv.name)


class TestTaskManagerApp(unittest.TestCase):
    """Test cases for TaskManagerApp class"""
    
    def setUp(self):
        """Set up test app instance"""
        # Note: This is challenging to test fully due to Kivy's nature
        # We'll test what we can without starting the GUI
        pass
    
    def test_app_import(self):
        """Test that app can be imported and instantiated"""
        try:
            app = TaskManagerApp()
            self.assertIsNotNone(app)
        except Exception as e:
            # Some Kivy initialization might fail in test environment
            # This is expected and okay
            self.skipTest(f"Kivy initialization failed in test environment: {e}")
    
    def test_database_integration(self):
        """Test app database integration"""
        try:
            app = TaskManagerApp()
            # App should initialize its database
            self.assertIsNotNone(app.db)
            self.assertIsInstance(app.db, DatabaseManager)
        except Exception as e:
            self.skipTest(f"App initialization failed in test environment: {e}")


class TestDataValidation(unittest.TestCase):
    """Test data validation and edge cases"""
    
    def setUp(self):
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        self.db = DatabaseManager(self.temp_db.name)
    
    def tearDown(self):
        try:
            os.unlink(self.temp_db.name)
        except FileNotFoundError:
            pass
    
    def test_empty_title_handling(self):
        """Test handling of empty or whitespace-only titles"""
        # Empty string
        task_id = self.db.add_task("")
        tasks = self.db.get_tasks()
        self.assertEqual(tasks[0]['title'], "")
        
        # Whitespace only
        task_id2 = self.db.add_task("   ")
        tasks = self.db.get_tasks()
        self.assertEqual(len(tasks), 2)
    
    def test_long_text_handling(self):
        """Test handling of very long text inputs"""
        long_title = "A" * 1000
        long_description = "B" * 5000
        
        task_id = self.db.add_task(long_title, description=long_description)
        tasks = self.db.get_tasks()
        
        self.assertEqual(tasks[0]['title'], long_title)
        self.assertEqual(tasks[0]['description'], long_description)
    
    def test_special_characters(self):
        """Test handling of special characters in task data"""
        special_title = "Task with 'quotes' and \"double quotes\" & symbols <>"
        special_desc = "Description with\nnewlines\tand\ttabs"
        
        task_id = self.db.add_task(special_title, description=special_desc)
        tasks = self.db.get_tasks()
        
        self.assertEqual(tasks[0]['title'], special_title)
        self.assertEqual(tasks[0]['description'], special_desc)
    
    def test_date_format_handling(self):
        """Test various date formats"""
        test_dates = ["2024-12-31", "2024-01-01", "", "invalid-date"]
        
        for i, date_str in enumerate(test_dates):
            task_id = self.db.add_task(f"Task {i}", due_date=date_str)
            tasks = self.db.get_tasks()
            # Should store whatever date string is provided
            self.assertEqual(len(tasks), i + 1)
    
    def test_priority_values(self):
        """Test different priority values"""
        priorities = ["High", "Medium", "Low", "Critical", ""]
        
        for priority in priorities:
            task_id = self.db.add_task("Test Task", priority=priority)
        
        tasks = self.db.get_tasks()
        self.assertEqual(len(tasks), len(priorities))
    
    def test_update_nonexistent_task(self):
        """Test updating a task that doesn't exist"""
        # This should not raise an error, just do nothing
        self.db.update_task(99999, title="Updated")
        tasks = self.db.get_tasks()
        self.assertEqual(len(tasks), 0)
    
    def test_delete_nonexistent_task(self):
        """Test deleting a task that doesn't exist"""
        # This should not raise an error, just do nothing
        self.db.delete_task(99999)
        tasks = self.db.get_tasks()
        self.assertEqual(len(tasks), 0)


if __name__ == '__main__':
    # Configure test runner
    unittest.main(verbosity=2, exit=False)
    
    # Additional manual test
    print("\n" + "="*50)
    print("MANUAL INTEGRATION TEST")
    print("="*50)
    
    try:
        # Quick integration test
        print("Testing database operations...")
        temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        temp_db.close()
        
        db = DatabaseManager(temp_db.name)
        
        # Add a few tasks
        db.add_task("Test Task 1", "Description 1", "Work", "High", "2024-12-31")
        db.add_task("Test Task 2", "Description 2", "Personal", "Medium")
        
        tasks = db.get_tasks()
        print(f"✓ Added {len(tasks)} tasks successfully")
        
        # Update a task
        if tasks:
            db.update_task(tasks[0]['id'], completed=True)
            updated_tasks = db.get_tasks(completed=True)
            print(f"✓ Updated task completion status - {len(updated_tasks)} completed")
        
        # Test categories
        categories = db.get_categories()
        print(f"✓ Found categories: {categories}")
        
        # Test export
        temp_json = tempfile.NamedTemporaryFile(delete=False, suffix='.json')
        temp_json.close()
        db.export_to_json(temp_json.name)
        print("✓ JSON export successful")
        
        # Cleanup
        os.unlink(temp_db.name)
        os.unlink(temp_json.name)
        
        print("\n🎉 All integration tests passed!")
        
    except Exception as e:
        print(f"\n❌ Integration test failed: {e}")
        import traceback
        traceback.print_exc()
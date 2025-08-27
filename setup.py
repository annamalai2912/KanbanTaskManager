#!/usr/bin/env python3
"""
Setup script for Task Manager Application
Supports packaging for desktop platforms (Windows, macOS, Linux)
"""

from setuptools import setup, find_packages
import os
import sys

# Read the contents of README file
this_directory = os.path.abspath(os.path.dirname(__file__))
try:
    with open(os.path.join(this_directory, 'README.md'), encoding='utf-8') as f:
        long_description = f.read()
except FileNotFoundError:
    long_description = "Cross-platform Task Manager built with Kivy"

# Version
VERSION = '1.0.0'

# Requirements
REQUIREMENTS = [
    'kivy>=2.2.0',
    'plyer>=2.1.0',
]

# Additional requirements for different platforms
PLATFORM_REQUIREMENTS = {
    'win32': ['pywin32>=306'],
    'darwin': [],
    'linux': [],
}

# Get platform-specific requirements
platform_deps = PLATFORM_REQUIREMENTS.get(sys.platform, [])

setup(
    name='task-manager',
    version=VERSION,
    description='Cross-platform Task Manager application built with Kivy',
    long_description=long_description,
    long_description_content_type='text/markdown',
    author='Your Name',
    author_email='your.email@example.com',
    url='https://github.com/yourusername/task-manager',
    
    packages=find_packages(),
    py_modules=['main'],
    
    install_requires=REQUIREMENTS + platform_deps,
    
    python_requires='>=3.8',
    
    classifiers=[
        'Development Status :: 4 - Beta',
        'Intended Audience :: End Users/Desktop',
        'License :: OSI Approved :: MIT License',
        'Operating System :: OS Independent',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Topic :: Office/Business :: Scheduling',
        'Topic :: Software Development :: Libraries :: Application Frameworks',
    ],
    
    keywords='task manager, productivity, kivy, cross-platform, todo, organizer',
    
    entry_points={
        'console_scripts': [
            'task-manager=main:main',
        ],
        'gui_scripts': [
            'task-manager-gui=main:TaskManagerApp.run',
        ],
    },
    
    # Include additional files
    include_package_data=True,
    package_data={
        '': ['*.md', '*.txt', '*.yml', '*.yaml'],
    },
    
    # Development dependencies
    extras_require={
        'dev': [
            'pytest>=7.0.0',
            'pytest-cov>=4.0.0',
            'black>=23.0.0',
            'flake8>=6.0.0',
            'mypy>=1.0.0',
        ],
        'build': [
            'pyinstaller>=5.0.0',
            'setuptools>=65.0.0',
            'wheel>=0.38.0',
        ],
    },
    
    # Project URLs
    project_urls={
        'Bug Reports': 'https://github.com/yourusername/task-manager/issues',
        'Source': 'https://github.com/yourusername/task-manager',
        'Documentation': 'https://github.com/yourusername/task-manager/wiki',
    },
)


def main():
    """Entry point for running the application directly"""
    from main import TaskManagerApp
    TaskManagerApp().run()


if __name__ == '__main__':
    main()
from setuptools import setup, find_packages

setup(
    name="clipboard-manager",
    version="1.0.0",
    description="A beautiful dark-themed clipboard history manager for Linux",
    author="Clipboard Manager Team",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    python_requires=">=3.9",
    install_requires=[
        "PySide6>=6.4.0",
    ],
    entry_points={
        "console_scripts": [
            "clipboard-manager=clipboard_manager.main:main",
        ],
    },
)

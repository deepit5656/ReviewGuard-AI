"""
conftest.py — shared pytest fixtures for ReviewGuard-AI backend tests.
"""
import sys
from pathlib import Path

# Make sure `backend` package is importable from tests/
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

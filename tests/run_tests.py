#!/usr/bin/env python3
"""Stdlib test runner (no pytest needed)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
loader = unittest.TestLoader()
suite = loader.discover(str(Path(__file__).parent), pattern="test_*.py")
result = unittest.TextTestRunner(verbosity=1).run(suite)
print(f"{result.testsRun - len(result.failures) - len(result.errors)}/{result.testsRun} passed")
sys.exit(0 if result.wasSuccessful() else 1)

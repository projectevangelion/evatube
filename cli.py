#!/usr/bin/env python3
"""Convenience CLI script at workspace root."""

import sys
import os

# Add src to sys.path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from evatube.__main__ import main

if __name__ == "__main__":
    main()

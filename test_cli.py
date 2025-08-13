#!/usr/bin/env python
"""Test CLI script."""

import sys
sys.argv = ['video-tasker']

from src.cli import main

if __name__ == "__main__":
    main()
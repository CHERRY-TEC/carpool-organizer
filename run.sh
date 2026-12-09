#!/bin/sh
cd "$(dirname "$0")"
if command -v python3 >/dev/null 2>&1; then
  python3 cli.py
elif command -v python >/dev/null 2>&1; then
  python cli.py
else
  echo "Python 3 is not installed. Install it from https://www.python.org/"
fi

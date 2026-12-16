"""Atalho antigo: abre o editor como aplicativo (a logica fica em appctl.py)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import appctl  # noqa: E402

appctl.main()

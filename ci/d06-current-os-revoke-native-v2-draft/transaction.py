"""Exact current OS V2 derived runtime module."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import support as adapter
exec(compile(adapter.derived('transaction.py'),__file__,'exec'),globals())

"""Çapraz import için moduller/ altındaki tüm dizinleri sys.path'e ekler."""
import sys
from pathlib import Path

for d in Path(__file__).resolve().parent.parent.iterdir():
    if d.is_dir():
        sys.path.insert(0, str(d))

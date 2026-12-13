
import json
from pathlib import Path

def load_characters():
    path = Path("data/characters.json")
    with path.open(encoding="utf-8") as f:
        items = json.load(f)
    if not items:
        raise RuntimeError("Add at least one character to data/characters.json.")
    return items

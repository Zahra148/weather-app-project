# css_loader.py
"""
Tiny CSS-like loader.
Supports a root selector with simple properties:
Example styles.css:

root {
  bg-color: #0f1720;
  fg-color: #e6eef6;
  button-bg: #0ea5a4;
  font-title: Inter,18,bold;
}
"""

from typing import Dict
import re

def parse_css_string(css_text: str) -> Dict[str,str]:
    props = {}
    # naive parse for key: value pairs inside root { ... }
    m = re.search(r"root\s*\{\s*(.*?)\s*\}", css_text, re.S)
    if not m:
        return {}
    body = m.group(1)
    for line in body.splitlines():
        line = line.strip()
        if not line or line.startswith("/*"):
            continue
        if ":" in line:
            key, val = line.split(":", 1)
            props[key.strip()] = val.strip().rstrip(";")
    return props

def load_css(path: str) -> Dict[str,str]:
    with open(path, "r", encoding="utf-8") as f:
        return parse_css_string(f.read())

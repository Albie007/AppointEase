# -*- coding: utf-8 -*-
"""
Scan all HTML templates for corrupted emoji encoding (double-encoded UTF-8)
and fix them by re-encoding correctly.
"""
import os

templates_dir = r'templates'
GARBLED = bytes([0xc3, 0xb0])  # UTF-8 encoding of ð (U+00F0) - indicates broken emoji


def fix_encoding(data):
    """Try to fix double-encoded UTF-8 by decoding as latin-1 then re-encoding as utf-8."""
    try:
        # The bytes were originally UTF-8, then mistakenly interpreted as latin-1
        # and stored again as UTF-8. Reverse: decode utf-8 -> get latin-1 str -> encode latin-1 -> decode utf-8
        text = data.decode('utf-8')
        fixed_bytes = text.encode('latin-1')
        result = fixed_bytes.decode('utf-8')
        return result
    except Exception:
        return None


fixed_count = 0
for root, dirs, files in os.walk(templates_dir):
    for fname in files:
        if not fname.endswith('.html'):
            continue
        path = os.path.join(root, fname)
        with open(path, 'rb') as f:
            data = f.read()
        
        if GARBLED not in data:
            continue  # No corruption detected, skip

        fixed = fix_encoding(data)
        if fixed:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(fixed)
            print(f"Fixed: {path}")
            fixed_count += 1
        else:
            print(f"Could not fix: {path}")

print(f"\nTotal fixed: {fixed_count}")

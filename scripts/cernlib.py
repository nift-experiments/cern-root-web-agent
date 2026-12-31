#!/usr/bin/env python3
"""Small shared helpers for CERN Nift migration preparation (stdlib only)."""
from __future__ import annotations
import hashlib, json, os, re, tempfile
from pathlib import Path
try:
    import orjson as _orjson
except Exception:
    _orjson = None

def read_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    try:
        return _orjson.loads(p.read_bytes()) if _orjson is not None else json.loads(p.read_text(encoding='utf-8'))
    except Exception:
        return default

def write_text_if_changed(path, text):
    p = Path(path); p.parent.mkdir(parents=True, exist_ok=True)
    data = text.encode('utf-8')
    if not p.exists():
        p.write_bytes(data); return True
    if p.read_bytes() == data:
        return False
    tmp = p.with_name(p.name + f'.tmp.{os.getpid()}')
    tmp.write_bytes(data); os.replace(tmp, p)
    return True

def write_json_if_changed(path, obj, compact=False, indent=1):
    if _orjson is not None:
        p = Path(path); p.parent.mkdir(parents=True, exist_ok=True)
        data = _orjson.dumps(obj)
        if p.exists() and p.read_bytes() == data: return False
        tmp = p.with_name(p.name + f'.tmp.{os.getpid()}')
        tmp.write_bytes(data); os.replace(tmp, p); return True
    if compact:
        text = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    else:
        text = json.dumps(obj, ensure_ascii=False, indent=indent)
    return write_text_if_changed(path, text)

def write_bytes_if_changed(path, data):
    p = Path(path); p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        p.write_bytes(data); return True
    if p.read_bytes() == data:
        return False
    tmp = p.with_name(p.name + f'.tmp.{os.getpid()}')
    tmp.write_bytes(data); os.replace(tmp, p)
    return True

def sha256_file(path, n=None):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while True:
            b = f.read(1 << 20)
            if not b: break
            h.update(b)
    return h.hexdigest()

def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()

def load_manifest(root):
    return read_json(Path(root)/'generated'/'manifest.json', {}) or {}

def save_manifest(root, manifest):
    return write_json_if_changed(Path(root)/'generated'/'manifest.json', manifest, compact=True)

def esc(s):
    import html
    return html.escape(str(s or ''), quote=False)

def attr(s):
    import html
    return html.escape(str(s or ''), quote=True)

def strip_tags(s):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s or '')).strip()

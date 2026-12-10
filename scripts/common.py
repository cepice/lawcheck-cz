"""Shared helpers for the lawcheck-cz pipeline."""
import gzip
import json
import sys


def utf8_stdout():
    """Make stdout UTF-8 even without -X utf8 (Windows defaults to cp1250)."""
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass


def stream_items(path, chunk=1 << 20):
    """Yield dicts from {"položky": [...]} in a gzipped e-Sbírka dump.

    Never loads the file into memory. Raises on unexpected EOF or when the
    top-level array is missing, so a truncated dump cannot look complete.
    """
    dec = json.JSONDecoder()
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        buf, pos = '', 0
        while '[' not in buf:
            more = f.read(chunk)
            if not more:
                raise ValueError(f'no top-level array in {path}')
            buf += more
        pos = buf.index('[') + 1
        while True:
            while pos < len(buf) and buf[pos] in ' \r\n\t,':
                pos += 1
            if pos >= len(buf):
                more = f.read(chunk)
                if not more:
                    raise ValueError(f'unexpected EOF in {path}')
                buf, pos = buf[pos:] + more, 0
                continue
            if buf[pos] == ']':
                return
            try:
                obj, end = dec.raw_decode(buf, pos)
            except ValueError:
                more = f.read(chunk)
                if not more:
                    raise
                buf, pos = buf[pos:] + more, 0
                continue
            pos = end
            if isinstance(obj, dict):
                yield obj
            if pos > 8 * chunk:
                buf, pos = buf[pos:], 0

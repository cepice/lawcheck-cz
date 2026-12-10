# to_ndjson.py - convert an e-Sbirka JSON dump once into N NDJSON parts.
# Subsequent checks can then scan parts in parallel with orjson (2x) or raw
# byte regex (5x), instead of re-parsing the gzip JSON every time.
# usage: python -X utf8 to_ndjson.py <dump.json.gz> <outdir> [parts]
import gzip, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import stream_items, utf8_stdout

utf8_stdout()
path, outdir = sys.argv[1], sys.argv[2]
parts = int(sys.argv[3]) if len(sys.argv) > 3 else 32
os.makedirs(outdir, exist_ok=True)
try:
    import orjson
    dumps = orjson.dumps
except ImportError:
    import json
    dumps = lambda o: json.dumps(o, ensure_ascii=False).encode()

files = [open(os.path.join(outdir, 'part-%03d.ndjson' % i), 'wb', buffering=1 << 20) for i in range(parts)]
try:
    for n, it in enumerate(stream_items(path)):
        files[n % parts].write(dumps(it) + b'\n')
        if n % 100000 == 0 and n:
            print(n, 'items', flush=True)
    print('done', n + 1, 'items ->', parts, 'parts in', outdir)
finally:
    for f in files:
        f.close()

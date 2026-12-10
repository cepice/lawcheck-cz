# 03_stream_fragments.py - stream e-Sbirka wording fragments and run text checks
# usage: python -X utf8 03_stream_fragments.py <003.json.gz> [outdir]
from datetime import date
import json, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import stream_items, utf8_stdout

utf8_stdout()
path = sys.argv[1]
outdir = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(path))

# letters only (no digits), case-insensitive, no newline crossing
DUP = re.compile(r'\b([^\W\d_]{2,})[ \t]+\1\b', re.UNICODE | re.IGNORECASE)
DATE = re.compile(r'\b(\d{1,2})\.\s*(\d{1,2})\.\s*(\d{4})\b')
LEGIT = {'od', 'na', 'za', 'po', 'je', 'se', 'ne', 'ze', 'ke', 've', 'by', 'až'}

def check_text(t):
    hits = []
    if not t:
        return hits
    for m in DUP.finditer(t):
        if m.group(1).lower() in LEGIT:
            continue
        hits.append(('dup-word', m.group(0), t[max(0, m.start() - 40):m.end() + 40]))
    for m in DATE.finditer(t):
        d, mo, y = map(int, m.groups())
        try:
            date(y, mo, d)
        except ValueError:
            hits.append(('impossible-date', m.group(0), t[max(0, m.start() - 40):m.end() + 40]))
    return hits

n = 0
out_path = os.path.join(outdir, 'frag_text_hits.jsonl')
with open(out_path, 'w', encoding='utf-8', newline='\n') as out:
    for it in stream_items(path):
        n += 1
        for k, v in it.items():
            if not isinstance(v, str) or not ('text' in k.lower() or 'obsah' in k.lower()):
                continue
            for kind, val, ctx in check_text(v):
                out.write(json.dumps({'fragment': it.get('iri'), 'kind': kind, 'match': val, 'ctx': ctx}, ensure_ascii=False) + '\n')
print('items', n)

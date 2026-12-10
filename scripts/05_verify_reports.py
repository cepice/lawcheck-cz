# 05_verify_reports.py - keep empty-target references that come from the
# current (latest dated) wording of their act, per act
# usage: python -X utf8 05_verify_reports.py <acts.json.gz> <empty_target_refs.jsonl.gz> [outdir]
import gzip, json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import stream_items, utf8_stdout

utf8_stdout()
acts_path, cands_path = sys.argv[1], sys.argv[2]
outdir = sys.argv[3] if len(sys.argv) > 3 else os.path.dirname(os.path.abspath(acts_path))

# latest dated wording version IRI per act; the 0000-00-00 stub means "unknown"
latest = {}
for it in stream_items(acts_path):
    lv = (it.get('právní-akt-znění-poslední') or {}).get('iri') or ''
    if lv and not lv.endswith('/0000-00-00'):
        latest[it['akt-iri']] = lv
print('acts with a dated latest version', len(latest))

# act part of a fragment IRI (numbers may be non-numeric, e.g. ul1/1945/n1)
ACT = re.compile(r'^(esel-esb:eli/cz/[^/]+/\d{4}/[^/]+)')
def act_of(iri):
    m = ACT.match(iri or '')
    return m.group(1) if m else None

cands = collections.defaultdict(dict)
for line in gzip.open(cands_path, 'rt', encoding='utf-8'):
    o = json.loads(line)
    a = act_of(o['src'])
    if a:
        cands[a][o['id']] = o  # dedupe: the same reference appears several times in 008

report = collections.Counter()
confirmed = []
for a, rows in cands.items():
    lv = latest.get(a) or ''
    for r in rows.values():
        is_latest = bool(lv) and r['src'].startswith(lv + '/')
        report[(r['typ'], is_latest)] += 1
        if is_latest:
            confirmed.append(r)

with gzip.open(os.path.join(outdir, 'empty_target_latest.jsonl.gz'), 'wt', encoding='utf-8', newline='\n') as f:
    for r in confirmed:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')

print('acts with empty-target refs', len(cands))
for k, v in sorted(report.items(), key=lambda x: -x[1]):
    print('type', k[0], 'in-latest-version', k[1], v)
print('saved', len(confirmed), 'empty-target refs from the latest wording of their act')

# 04_dangling.py - find references whose target does not exist in e-Sbirka fragments
# usage: python -X utf8 04_dangling.py <008.json.gz> <003.json.gz> [outdir]
from itertools import islice
import hashlib, json, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import stream_items, utf8_stdout

utf8_stdout()
refs_path, frags_path = sys.argv[1], sys.argv[2]
outdir = sys.argv[3] if len(sys.argv) > 3 else os.path.dirname(os.path.abspath(refs_path))

def h(s):
    return int.from_bytes(hashlib.blake2b(s.encode(), digest_size=16).digest(), 'big')

targets, empty, doc_ids_target = {}, [], collections.Counter()
for it in stream_items(refs_path):
    if it.get('odkaz-je-externí'):
        continue
    tg = it.get('znění-fragment-cíl') or []
    if not tg:
        empty.append((it.get('odkaz-id'), (it.get('znění-fragment-zdroj') or {}).get('iri'),
                      it.get('odkaz-citace-cíl'), it.get('cis-esb-typ-vazba-odkazu-položka')))
        continue
    for t in tg:
        iri = t.get('iri')
        if not iri:
            continue
        targets[h(iri)] = iri
        if t.get('znění-dokument-id') is not None:
            doc_ids_target[t['znění-dokument-id']] += 1
print('distinct target fragments', len(targets), 'empty-target refs', len(empty))

doc_ids_frag = set()
found = n = 0
for it in stream_items(frags_path):
    n += 1
    did = it.get('znění-dokument-id')
    if did is not None:
        doc_ids_frag.add(did)
    k = h(it.get('iri') or '')
    if k in targets:
        del targets[k]
        found += 1
print('fragments scanned', n, 'target fragments found', found, 'dangling target fragments', len(targets))
missing_docs = {k: v for k, v in doc_ids_target.items() if k not in doc_ids_frag}
print('target documents referenced', len(doc_ids_target), 'missing from 003', len(missing_docs),
      'refs affected', sum(missing_docs.values()))

CAP = 500000
with open(os.path.join(outdir, 'dangling_targets.json'), 'w', encoding='utf-8', newline='\n') as f:
    json.dump({'dangling_fragments': list(islice(targets.values(), CAP)),
               'truncated_dangling': len(targets) > CAP,
               'missing_doc_ids': {str(k): v for k, v in islice(missing_docs.items(), CAP)},
               'truncated_missing_docs': len(missing_docs) > CAP,
               'empty_target_refs': empty[:CAP]}, f, ensure_ascii=False)

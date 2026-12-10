# 01_refs.py - inspect cross-references from e-Sbirka 008PravniAktOdkaz dump
# usage: python -X utf8 01_refs.py <008.json.gz>
import collections, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import stream_items, utf8_stdout

utf8_stdout()
path = sys.argv[1]
n = ext = rev = empty = 0
typ = collections.Counter()
for it in stream_items(path):
    n += 1
    if it.get('odkaz-je-externí'):
        ext += 1
    if it.get('odkaz-vyžaduje-revizi'):
        rev += 1
    if not it.get('odkaz-je-externí') and not it.get('znění-fragment-cíl'):
        empty += 1
    typ[it.get('cis-esb-typ-vazba-odkazu-položka')] += 1
print('refs', n)
print('external', ext)
print('requires-revision', rev)
print('empty-target (internal)', empty)
print('typ', typ.most_common(40))

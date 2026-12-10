#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
10_text_checks.py - one streaming pass over e-Sbirka 003 wording fragments that
feeds all text-level detectors for Czech law:

  1. dup_words        - duplicate consecutive words ("se se", "které které")
  2. impossible_dates - 31 April, 30 February, 29 Feb in a non-leap year, ...
  3. inverted_ranges  - "od 1. 6. 2020 do 31. 5. 2020", "X až Y" with Y < X
  4. zero_refs        - "§ 0", "odst. 0", par_0/odst_0 in the fragment IRI
  5. numbering        - duplicate paragraph labels in one act, and gaps
  6. use_before_def   - a defined term used in an earlier provision than its
                        definition ("se rozumí", "dále jen", "ve smyslu")

Only the CURRENT (latest) wording of each act is checked: fragment IRIs are
matched against právní-akt-znění-poslední from 002PravniAkt.json.gz. 003 is
streamed with JSONDecoder.raw_decode and never loaded into memory.

usage:
  python -X utf8 10_text_checks.py [--limit N] [--out DIR]
"""
import argparse, collections, datetime, gzip, json, os, re, sys, time

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# the wording text lives in these two fields (many fragments have neither)
TEXT_KEYS = ('znění-fragment-citace-text', 'znění-fragment-označení-uzlu-text')

CLASSES = ('dup_words', 'impossible_dates', 'inverted_ranges', 'zero_refs',
           'numbering', 'use_before_def')

# ---------------------------------------------------------------- streaming

def stream_items(path):
    """Yield dicts from {"položky": [ {...}, ... ]} without loading everything."""
    dec = json.JSONDecoder()
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        buf = f.read(1 << 20)
        i = buf.index('[') + 1
        while True:
            # skip whitespace and separators, refilling if needed
            while True:
                while i < len(buf) and buf[i] in ' \r\n\t,':
                    i += 1
                if i < len(buf):
                    break
                more = f.read(1 << 20)
                if not more:
                    return
                buf = buf[i:] + more
                i = 0
            if buf[i] == ']':
                return
            try:
                obj, end = dec.raw_decode(buf, i)
            except ValueError:
                more = f.read(1 << 20)
                if not more:
                    return
                buf = buf[i:] + more
                i = 0
                continue
            yield obj
            i = end
            if i > (1 << 22):           # drop consumed prefix now and then
                buf = buf[i:]
                i = 0

# ---------------------------------------------------------------- IRI helpers

def split_iri(iri):
    """esel-esb:eli/cz/sb/1918/28/2020-01-01/dokument/norma/par_5
       -> (act 'esel-esb:eli/cz/sb/1918/28', wording '.../2020-01-01', tokens)"""
    k = iri.find('/dokument')
    if k < 0:
        return None, None, None
    word = iri[:k]
    act = '/'.join(word.split('/')[:5])
    rest = iri[k + len('/dokument'):].strip('/')
    tokens = tuple(t for t in rest.split('/') if t) if rest else ()
    return act, word, tokens

PAR = re.compile(r'^par_(\d+)([a-z]?)$')
ODST = re.compile(r'^odst_(\d+)$')

def order_key(tokens):
    """Position of a fragment inside its act: (paragraph, letter suffix, odst)."""
    par = None
    odst = 0
    for t in tokens:
        m = PAR.match(t)
        if m:
            par = (int(m.group(1)), m.group(2))
            odst = 0
        else:
            m = ODST.match(t)
            if m and par:
                odst = int(m.group(1))
    if par is None:
        return None
    return (par[0], par[1], odst)

# ---------------------------------------------------------------- metadata

def load_latest(acts_path):
    """act IRI -> IRI of its latest wording version."""
    d = json.load(gzip.open(acts_path, 'rt', encoding='utf-8'))
    items = d[list(d)[0]]
    del d
    latest = {}
    for it in items:
        act = it.get('akt-iri')
        lv = it.get('právní-akt-znění-poslední')
        if act and lv:
            latest[act] = lv['iri']
    return latest

def load_repealed(cons_path):
    """(act, 'par_N') of paragraphs targeted by a repeal instruction in 007.
    whole = the paragraph node itself was the target, any_sub = some sub-unit."""
    whole, any_sub = set(), set()
    if not cons_path or not os.path.exists(cons_path):
        return whole, any_sub
    for it in stream_items(cons_path):
        typ = it.get('cis-esb-typ-novelizační-instrukce-položka')
        if typ not in ('ZRUSCAST', 'ZRUSPRED'):
            continue
        for field in ('znění-fragment-zdroj', 'znění-fragment-cíl'):
            ref = it.get(field)
            if not ref:
                continue
            act, _word, tokens = split_iri(ref.get('iri') or '')
            if not act or not tokens:
                continue
            for idx, t in enumerate(tokens):
                if PAR.match(t):
                    key = (act, t)
                    if idx == len(tokens) - 1:
                        whole.add(key)
                    any_sub.add(key)
                    break
    return whole, any_sub

# ---------------------------------------------------------------- output

class Findings:
    def __init__(self, outdir):
        self.files = {k: open(os.path.join(outdir, k + '.jsonl'), 'w', encoding='utf-8')
                      for k in CLASSES}
        self.count = collections.Counter()
        self.by_act = collections.Counter()
        self.by_conf = collections.Counter()

    def write(self, kind, act, fragment, ctx, conf, why):
        self.files[kind].write(json.dumps({
            'kind': kind, 'act': act, 'fragment': fragment,
            'ctx': ctx, 'confidence': conf, 'why': why,
        }, ensure_ascii=False) + '\n')
        self.count[kind] += 1
        self.by_act[(act, kind)] += 1
        self.by_conf[(kind, conf)] += 1

    def close(self):
        for f in self.files.values():
            f.close()

def ctx_of(text, start, end, pad=80):
    s = max(0, start - pad)
    e = min(len(text), end + pad)
    c = re.sub(r'\s+', ' ', text[s:e]).strip()
    return ('...' if s else '') + c + ('...' if e < len(text) else '')

# ---------------------------------------------------------------- 1. duplicate words

DUP = re.compile(r'\b(\w+)\s+\1\b', re.IGNORECASE | re.UNICODE)

# repetitions that are legitimate Czech (enumerations, conjunctions)
DUP_SKIP = {'a', 'i', 'ani', 'či', 'nebo', 'buď'}
# roman numerals repeat legitimately when two lists are joined ("II II.")
ROMAN = re.compile(r'^[IVXLC]+$')
# function words that can hardly ever repeat legitimately
DUP_FUNC_HIGH = {'v', 've', 'na', 'do', 'od', 'po', 'za', 'ze', 'k', 'ku', 's',
                 'z', 'o', 'u', 'při', 'pro', 'pod', 'nad', 'bez', 'mezi',
                 'podle', 'jako', 'jen', 'už', 'také', 'než', 'před', 'přes',
                 'být', 'není', 'který', 'která', 'které', 'kteří'}
# function words where a repetition is suspicious but can be grammatical
DUP_FUNC_MED = {'se', 'si', 'je', 'by', 'byl', 'byla', 'bylo', 'jsou',
                'tento', 'tato', 'toto', 'tohoto', 'tomto', 'tím', 'té',
                'ten', 'ta', 'to', 'že'}

def check_dup_words(fd, act, iri, text, cap):
    n = 0
    for m in DUP.finditer(text):
        tok = m.group(1)
        low = tok.lower()
        if any(ch.isdigit() for ch in tok) or low in DUP_SKIP or ROMAN.match(tok):
            continue
        if len(tok) < 2 and low not in DUP_FUNC_HIGH:   # single letters: only v v, k k, ...
            continue
        if low in DUP_FUNC_HIGH:
            conf = 'high'
        elif low in DUP_FUNC_MED:
            conf = 'medium' if low != 'to' else 'low'
        elif len(tok) >= 4:
            conf = 'high'
        else:
            conf = 'medium'
        fd.write('dup_words', act, iri, ctx_of(text, m.start(), m.end()), conf,
                 'same word twice in a row (%r); not a known legitimate repetition' % tok)
        n += 1
        if n >= cap:
            return

# ---------------------------------------------------------------- 2. impossible dates

MONTHS = {'ledna': 1, 'února': 2, 'března': 3, 'dubna': 4, 'května': 5,
          'června': 6, 'července': 7, 'srpna': 8, 'září': 9, 'října': 10,
          'listopadu': 11, 'prosince': 12}
_MON = '|'.join(MONTHS)
DATE_NUM = re.compile(r'\b(\d{1,2})\.\s*(\d{1,2})\.\s*(\d{4})\b')
DATE_WORD = re.compile(r'\b(\d{1,2})\.\s*(' + _MON + r')\s*(\d{4})\b')
DATE_NOYEAR = re.compile(r'\b(\d{1,2})\.\s*(\d{1,2})\.(?!\s*\d)')

def leap(y):
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)

def days_in_month(y, m):
    if m == 2:
        return 29 if leap(y) else 28
    return 30 if m in (4, 6, 9, 11) else 31

def check_dates(fd, act, iri, text, cap):
    n = 0
    for rx, kind in ((DATE_NUM, 'num'), (DATE_WORD, 'word')):
        for m in rx.finditer(text):
            if kind == 'num':
                d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
            else:
                d, mo, y = int(m.group(1)), MONTHS[m.group(2)], int(m.group(3))
            if not (1 <= mo <= 12):
                why = 'month %d does not exist' % mo
            elif not (1 <= d <= 31) or d > days_in_month(y, mo):
                why = 'day %d does not exist in month %d of %d' % (d, mo, y)
                if mo == 2 and d == 29:
                    why = '29 February in %d, which is not a leap year' % y
            else:
                continue
            fd.write('impossible_dates', act, iri, ctx_of(text, m.start(), m.end()),
                     'high', why)
            n += 1
            if n >= cap:
                return
    for m in DATE_NOYEAR.finditer(text):
        d, mo = int(m.group(1)), int(m.group(2))
        if 1 <= mo <= 12 and 1 <= d <= 31 and d > days_in_month(2000, mo):
            fd.write('impossible_dates', act, iri, ctx_of(text, m.start(), m.end()),
                     'medium', 'day %d does not exist in month %d (no year given)' % (d, mo))
            n += 1
            if n >= cap:
                return

# ---------------------------------------------------------------- 3. inverted ranges

_D = r'(?:\d{1,2}\.\s*\d{1,2}\.\s*\d{4}|\d{1,2}\.\s*(?:' + _MON + r')\s*\d{4})'
RANGE_RX = (
    (re.compile(r'\bod\s+(' + _D + r')\s+do\s+(' + _D + r')'), 'od ... do ...'),
    (re.compile(r'(' + _D + r')\s+až\s+(?:do\s+)?(' + _D + r')'), '... až ...'),
    (re.compile(r'nejd\u0159\u00edve\s+(' + _D + r')(?:\s+a)?\s+nejpozd\u011bji\s+(' + _D + r')'),
     'nejdříve ... nejpozději ...'),
)

def parse_date_str(s):
    m = DATE_NUM.search(s)
    if m:
        return int(m.group(3)), int(m.group(2)), int(m.group(1))
    m = DATE_WORD.search(s)
    if m:
        return int(m.group(3)), MONTHS[m.group(2)], int(m.group(1))
    return None

def check_ranges(fd, act, iri, text, cap):
    n = 0
    for rx, label in RANGE_RX:
        for m in rx.finditer(text):
            a, b = parse_date_str(m.group(1)), parse_date_str(m.group(2))
            if a and b and b < a:
                fd.write('inverted_ranges', act, iri, ctx_of(text, m.start(), m.end()),
                         'high', 'range %s: end %d.%d.%d is before start %d.%d.%d' % (
                             label, b[2], b[1], b[0], a[2], a[1], a[0]))
                n += 1
                if n >= cap:
                    return

# ---------------------------------------------------------------- 4. zero references

ZERO_RX = re.compile(r'(?:§|\bodst\.?)\s*0(?!\d)')

def check_zero(fd, act, iri, text, cap):
    n = 0
    for m in ZERO_RX.finditer(text):
        fd.write('zero_refs', act, iri, ctx_of(text, m.start(), m.end()), 'high',
                 'reference to %r (paragraph 0 does not exist)' % m.group(0).strip())
        n += 1
        if n >= cap:
            return

# ---------------------------------------------------------------- per-act state

DEF_PATTERNS = (
    (re.compile(r'„([^“]{2,80})“\s*(?:(?:se|si)\s+)?rozumí'), 'quoted'),
    (re.compile(r'rozumí\s*„([^“]{2,80})“'), 'quoted'),
    (re.compile(r'dále\s+jen\s*„([^“]{2,80})“'), 'abbrev'),
    (re.compile(r'(?<![\w])([A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ][\wá-žěščřžýáíéůúňťď]+(?:\s+[a-zá-ž][\wá-ž]+){0,3})\s+(?:se|si)\s+rozumí(?!\s*„)'), 'rozumí'),
    (re.compile(r'([^.;„“]{3,60}?)\s+ve\s+smyslu\s+(?:tohoto\s+)?zákona'), 'smysl'),
)
# terms too generic to make a useful use-before-definition finding
DEF_GENERIC = {'zákon', 'zákonem', 'tento zákon', 'osoba', 'osobou', 'věc',
               'soud', 'stát', 'orgán', 'den', 'doba', 'právo', 'úřad'}
MAX_TERMS = 400
SKIP_TOKENS = ('prilohy', 'poznamkypodcarou', 'novela', 'prefix', 'postfix')

def norm_term(t):
    t = re.sub(r'\s+', ' ', t).strip(' .,;:()[]«»„“"\'')
    return t.lower()

class ActState:
    """Persistent per-act state; the bulk (texts, par_paths) is dropped after
    each contiguous run of the act, the small summaries are kept to the end."""
    __slots__ = ('act', 'mask', 'dups', 'defs', 'first_use', 'texts', 'par_paths')

    def __init__(self, act):
        self.act = act
        self.mask = 0            # bit N set = paragraph par_N exists
        self.dups = []           # (label, prefix, iri, first prefix, first iri)
        self.defs = {}           # term -> (order key, seq, fragment IRI, ctx, how)
        self.first_use = {}      # term -> (order key, seq, fragment IRI, ctx)
        self.texts = []          # (order key, seq, fragment IRI, text) of the run
        self.par_paths = {}      # 'par_5' -> {prefix tuple: fragment IRI} of the run

def add_to_act(st, key, iri, tokens, text, seq):
    if key is not None and not any(t in SKIP_TOKENS for t in tokens):
        st.texts.append((key, seq, iri, text))
    if tokens and not any(t in SKIP_TOKENS for t in tokens):
        for idx, t in enumerate(tokens):
            if PAR.match(t):
                d = st.par_paths.setdefault(t, {})
                pref = tokens[:idx + 1]
                if pref not in d and len(d) < 8:
                    d[pref] = iri
                break

def collect_defs(st):
    for key, seq, iri, text in st.texts:
        if key is None:
            continue
        for rx, how in DEF_PATTERNS:
            for m in rx.finditer(text):
                term = norm_term(m.group(1))
                if not (2 <= len(term) <= 80) or not re.search(r'[a-zá-ž]', term):
                    continue
                if term in DEF_GENERIC or term in st.defs:
                    continue
                if len(st.defs) >= MAX_TERMS:
                    return
                st.defs[term] = (key, seq, iri, ctx_of(text, m.start(), m.end()), how)

def term_regex(terms):
    parts = []
    for t in sorted(terms, key=len, reverse=True):
        p = re.escape(t)
        if t[0].isalnum():
            p = r'(?<!\w)' + p
        if t[-1].isalnum():
            p = p + r'(?!\w)'
        parts.append(p)
    return re.compile('|'.join(parts), re.IGNORECASE)

def record_uses(st):
    if not st.defs:
        return
    rx = term_regex(st.defs)
    for key, seq, iri, text in st.texts:
        if key is None:
            continue
        for m in rx.finditer(text):
            term = norm_term(m.group(0))
            if term in st.first_use or term not in st.defs:
                continue
            st.first_use[term] = (key, seq, iri, ctx_of(text, m.start(), m.end()))

def merge_run(st, fd):
    """Merge one contiguous run of the act into the persistent summary."""
    for label, prefixes in st.par_paths.items():
        m = PAR.match(label)
        if m:
            st.mask |= 1 << int(m.group(1))
        if len(prefixes) > 1:
            items = sorted(prefixes.items())
            first_pref, first_iri = items[0]
            for pref, iri in items[1:]:
                if len(st.dups) < 50:
                    st.dups.append((label, pref, iri, first_pref, first_iri))
    collect_defs(st)
    record_uses(st)
    st.texts = []
    st.par_paths = {}

def emit_numbering(fd, st, repealed_whole, repealed_any):
    act = st.act
    for label, pref, iri, first_pref, first_iri in st.dups:
        fd.write('numbering', act, iri, 'paragraph %s at /%s' % (label, '/'.join(pref)),
                 'medium',
                 'duplicate paragraph label %s: already at /%s (%s)' % (
                     label, '/'.join(first_pref), first_iri))
    # gaps in the plain integer sequence (mask bit N = § N)
    mask = st.mask
    if not mask:
        return
    top = mask.bit_length()
    prev = None
    gaps = 0
    for n in range(1, top + 1):
        if not (mask >> n) & 1:
            continue
        if prev is not None:
            for miss in range(prev + 1, n):
                key = (act, 'par_%d' % miss)
                if key in repealed_whole or key in repealed_any:
                    continue
                fd.write('numbering', act, '', 'paragraph %d missing between § %d and § %d' % (
                    miss, prev, n), 'low',
                    'no paragraph %d between § %d and § %d and no repeal of it in 007 '
                    '(may still be a repealed or never-used number)' % (miss, prev, n))
                gaps += 1
                if gaps >= 20:
                    return
        prev = n

def emit_use_before_def(fd, st):
    for term, (ukey, _useq, uiri, uctx) in st.first_use.items():
        d = st.defs.get(term)
        if not d:
            continue
        dkey, _dseq, _diri, dctx, how = d
        if ukey >= dkey:
            continue
        fd.write('use_before_def', st.act, uiri, uctx, 'medium' if how in ('quoted', 'abbrev') else 'low',
                 'term %r used at par %s before its definition at par %s (%r)' % (
                     term, ukey[0:2], dkey[0:2], dctx))

# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--frags', default=os.path.join(PROJECT, '003.json.gz'))
    ap.add_argument('--acts', default=os.path.join(PROJECT, '002PravniAkt.json.gz'))
    ap.add_argument('--cons', default=os.path.join(PROJECT, '007.json.gz'))
    ap.add_argument('--out', default=os.path.join(PROJECT, 'out'))
    ap.add_argument('--text-keys', default=','.join(TEXT_KEYS),
                    help='comma separated 003 fields that carry the wording text')
    ap.add_argument('--limit', type=int, default=0, help='stop after N 003 items (testing)')
    ap.add_argument('--no-repealed', action='store_true', help='skip loading 007')
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    text_keys = tuple(k for k in args.text_keys.split(',') if k)
    t0 = time.time()
    print('loading 002 (latest wording per act) ...', file=sys.stderr, flush=True)
    latest = load_latest(args.acts)
    print('acts: %d  (%.1fs)' % (len(latest), time.time() - t0), file=sys.stderr, flush=True)

    repealed_whole, repealed_any = (set(), set())
    if not args.no_repealed:
        print('loading 007 (repealed paragraphs) ...', file=sys.stderr, flush=True)
        repealed_whole, repealed_any = load_repealed(args.cons)
        print('repealed paragraph targets: %d / any sub-unit: %d  (%.1fs)' % (
            len(repealed_whole), len(repealed_any), time.time() - t0),
            file=sys.stderr, flush=True)

    fd = Findings(args.out)
    states = {}
    n = ncur = seq = 0
    act = None
    st = None
    cap = 50

    try:
        for it in stream_items(args.frags):
            n += 1
            if args.limit and n > args.limit:
                break
            iri = it.get('iri') or ''
            a, _word, tokens = split_iri(iri)
            if a != act:
                if st is not None:
                    merge_run(st, fd)
                act = a
                st = states.get(a)
                if st is None and a and a in latest:
                    st = states[a] = ActState(a)
            if st is None or a not in latest or not iri.startswith(latest[a] + '/'):
                continue
            ncur += 1
            seq += 1
            text = ' '.join(v for v in (it.get(k) for k in text_keys) if isinstance(v, str) and v)
            key = order_key(tokens)
            add_to_act(st, key, iri, tokens, text, seq)
            if tokens and any(t in ('par_0', 'odst_0') for t in tokens):
                fd.write('zero_refs', a, iri, '/'.join(tokens), 'high',
                         'fragment IRI path contains %s (paragraph 0 does not exist)' %
                         ', '.join(t for t in tokens if t in ('par_0', 'odst_0')))
            if text:
                check_dup_words(fd, a, iri, text, cap)
                check_dates(fd, a, iri, text, cap)
                check_ranges(fd, a, iri, text, cap)
                check_zero(fd, a, iri, text, cap)
            if n % 500000 == 0:
                el = time.time() - t0
                print('items %d  current %d  %.0f it/s  findings %d' % (
                    n, ncur, n / el, sum(fd.count.values())), file=sys.stderr, flush=True)
        if st is not None:
            merge_run(st, fd)
        for a in sorted(states):
            s = states[a]
            emit_numbering(fd, s, repealed_whole, repealed_any)
            emit_use_before_def(fd, s)
    finally:
        fd.close()

    elapsed = time.time() - t0
    by_act = collections.defaultdict(dict)
    for (a, kind), c in fd.by_act.items():
        by_act[a][kind] = c
    summary = {
        'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
        'seconds': round(elapsed, 1),
        'items_scanned': n,
        'fragments_in_current_wording': ncur,
        'acts_with_findings': len(by_act),
        'limit': args.limit or None,
        'counts': {k: fd.count.get(k, 0) for k in CLASSES},
        'by_confidence': {k: {c: fd.by_conf.get((k, c), 0) for c in ('high', 'medium', 'low')}
                          for k in CLASSES},
        'by_act': dict(sorted(by_act.items())),
        'notes': [
            'Only the latest consolidated wording of each act was checked (002 právní-akt-znění-poslední).',
            'Consolidated wording is informative; the announced Sbírka zákonů text is authoritative.',
            'numbering gaps are low confidence: repealed provisions legitimately leave gaps; 007 repeal targets were used to suppress known ones.',
            'Duplicate paragraph labels are only detected within a contiguous run of an act in 003; cross-run duplicates are missed.',
        ],
    }
    with open(os.path.join(args.out, 'summary.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print('done: %d items, %d current fragments, %.1fs' % (n, ncur, elapsed), file=sys.stderr)
    for k in CLASSES:
        print('  %-16s %d' % (k, fd.count.get(k, 0)), file=sys.stderr)

if __name__ == '__main__':
    main()

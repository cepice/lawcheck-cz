# parallel_scan.py - scan NDJSON parts in parallel.
# Two modes:
#   regex  - raw byte regex over each line, no JSON parsing (fastest)
#   parse  - orjson.loads each line and apply a Python expression
# usage:
#   python -X utf8 parallel_scan.py regex <parts-dir> "<regex>" [workers]
#   python -X utf8 parallel_scan.py parse <parts-dir> "<expr over o>" [workers]
# Prints per-part and total counts plus a few example hits.
import glob, os, re, sys
from concurrent.futures import ProcessPoolExecutor

def scan_regex(args):
    path, pattern = args
    rx = re.compile(pattern.encode())
    n = 0
    ex = []
    with open(path, 'rb') as f:
        for line in f:
            if rx.search(line):
                n += 1
                if len(ex) < 3:
                    ex.append(line[:300].decode('utf-8', 'replace'))
    return os.path.basename(path), n, ex

def scan_parse(args):
    path, expr = args
    import orjson
    code = compile(expr, '<expr>', 'eval')
    n = 0
    ex = []
    with open(path, 'rb') as f:
        for line in f:
            o = orjson.loads(line)
            if eval(code, {'o': o, 're': re}):
                n += 1
                if len(ex) < 3:
                    ex.append(line[:300].decode('utf-8', 'replace'))
    return os.path.basename(path), n, ex

def main():
    mode, parts_dir, query = sys.argv[1], sys.argv[2], sys.argv[3]
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else os.cpu_count()
    paths = sorted(glob.glob(os.path.join(parts_dir, '*.ndjson')))
    fn = scan_regex if mode == 'regex' else scan_parse
    total = 0
    with ProcessPoolExecutor(workers) as ex:
        for name, n, examples in ex.map(fn, [(p, query) for p in paths]):
            total += n
            print(name, n)
            for e in examples:
                print('   ', e)
    print('total hits:', total)

if __name__ == '__main__':
    main()

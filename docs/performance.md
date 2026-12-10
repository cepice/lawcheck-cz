# Výkon / Performance

Měřeno 2026-12-10 na Windows, Python 3.14, 6 jader.

## Kde se čas ztrácí

| Krok | Propustnost |
|---|---|
| gzip dekomprese (stdlib) | 367 MB/s (25 GB dump ≈ 70 s) |
| parsování položek (stdlib `raw_decode`) | **37 tisíc položek/s** (29 M fragmentů ≈ 13 min) |
| parsování NDJSON řádků (orjson) | **80 tisíc položek/s** (2,2×) |
| syrový bajtový regex nad NDJSON | **200 tisíc položek/s** (5,4×) |

`isal` (zrychlená dekomprese) na Windows/Python 3.14 nemá zkompilovaný modul, takže gzip zůstává
stdlib – dekomprese ale není úzké hrdlo, tím je opakované parsování téhož dumpu.

## Architektura „index jednou, skenuj mnohokrát"

```
python -X utf8 scripts\to_ndjson.py 003.json.gz ndjson\003 32   # jednorázově, ~13 min
python -X utf8 scripts\parallel_scan.py regex ndjson\003 "<regex>" 6
python -X utf8 scripts\parallel_scan.py parse ndjson\003 "o.get('znění-fragment-odlišná-účinnost')" 6
```

- Konverze: jeden pomalý průchod, 32 NDJSON částí (~25 GB, `ndjson/` je v .gitignore).
- Každá další kontrola: paralelně přes části; regex režim neparsuje JSON vůbec,
  parse režim používá orjson. Při 6 jádrech ~10-30× rychlejší než opakovaný stdlib průchod.
- Vhodné pro nové kontroly, které půjdou opakovaně nad stejným korpusem.

### Naměřené zrychlení (008, 12 162 869 odkazů, 6 jader)

| Postup | Čas |
|---|---|
| stdlib průchod (odhad z 37 tis./s) | ~5,5 min |
| paralelní orjson parse nad 16 částmi | **31,8 s** (~10×) |
| paralelní bajtový regex nad 16 částmi | **13,0 s** (~25×) |

Konverze 008 na NDJSON: 522 s jednorázově.

### Naměřené zrychlení (003, 29 038 863 fragmentů, 6 jader)

| Postup | Čas |
|---|---|
| stdlib průchod (odhad z 37 tis./s) | ~13 min |
| paralelní orjson parse nad 32 částmi | **55,6 s** (~14×) |
| paralelní bajtový regex nad 32 částmi | **35,3 s** (~22×) |

Konverze 003 na NDJSON: 1 258 s jednorázově (~25 GB, `ndjson/` v .gitignore).

## Lean

Lean build je malý (`lake build` ~9 s, jeden modul) a inkrementální – škálování tam znamená
přidávat tvrzení, ne zrychlovat. Pro paralelní build více modulů slouží `lake build -j`.

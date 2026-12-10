# lawcheck-cz

Formalize Czech law (e-Sbírka) and find contradictions / broken references, in the
spirit of dvns-law (Italian law in Lean).

## Formal core in Lean (lean/)

`lean/Lawcheck.lean` formalises the core reference-validity notions – a provision's
life interval, a reference's validity interval, dangling and never-existing targets –
and proves `dangling_not_overlaps` and `neverExisted_no_overlap`. Lean 4, no Mathlib:

```
cd lean
lake build
```

## Data sources (open, no registration)

- e-Sbírka open data: https://opendata.eselpoint.cz/datove-sady-esbirka/
  - 002PravniAkt (acts)            5.5 MB
  - 003PravniAktZneniFragment      1.2 GB   consolidated wording fragments
  - 007PravniAktKonsolidacniVazba   20 MB   which amendment changed which fragment
  - 008PravniAktOdkaz              329 MB   cross-references between provisions
- SPARQL endpoint: https://opendata.eselpoint.cz/sparql (keyless)

## Error classes (V1)

1. Reference to a repealed (§ 57) provision
2. Reference to a provision that never existed / was annulled by the Constitutional Court
3. Reference that will break on a future date (temporary provisions)
4. Duplicate words (typographic errors)
5. Impossible dates (e.g. 31 April)
6. Terms expired at the moment the act was published

## Text-level checks (scripts/10_text_checks.py)

One streaming pass over `003.json.gz` (never `json.load`-ed: items are decoded with
`JSONDecoder.raw_decode`), restricted to the **current (latest) wording** of each act
(`právní-akt-znění-poslední` from 002). It feeds six detectors:

| class | file in `out/` | what it flags |
|---|---|---|
| 1 | `dup_words.jsonl` | the same word twice in a row (`se se`, `které které`, `v v`), minus legitimate repetitions (`a a` in enumerations, `i i`, `ani ani`, `buď buď`, numerals) |
| 2 | `impossible_dates.jsonl` | 31 April, 30 February, 31 June/September/November, 29 February in a non-leap year (leap rule incl. centuries), month 13, day 32; also impossible day/month without a year (medium) |
| 3 | `inverted_ranges.jsonl` | `od X do Y`, `X až Y`, `nejdříve X nejpozději Y` where Y < X |
| 4 | `zero_refs.jsonl` | `§ 0`, `odst. 0` in the text and `par_0`/`odst_0` in the fragment IRI |
| 5 | `numbering.jsonl` | the same `§ N` twice in one act (medium) and missing `§ N` between existing numbers (low; suppressed when 007 records a repeal of that paragraph) |
| 6 | `use_before_def.jsonl` | a term defined by `„X“ se rozumí`, `rozumí „X“`, `dále jen „X“` or `ve smyslu zákona` used in an earlier paragraph than its definition (medium for quoted terms, low otherwise) |

Each line is `{kind, act (ELI IRI), fragment (IRI), ctx (surrounding text),
confidence (low/medium/high), why}`; `out/summary.json` has the counts per class,
per confidence and per act. The wording text is taken from
`znění-fragment-citace-text` and `znění-fragment-označení-uzlu-text` (most fragments
carry only a short heading such as `§ 5.`, many carry none); `--text-keys` overrides
that if the dump ever gains a full-text field.

```
python -X utf8 scripts/10_text_checks.py                  # full run -> out/
python -X utf8 scripts/10_text_checks.py --limit 200000   # quick test
python -X utf8 scripts/10_text_checks.py --no-repealed    # skip the 007 pass
```

## Notes

- The official Collection of Laws is authoritative; this is an informative analysis.
- Field names in the JSON dumps are Czech with diacritics, e.g. `akt-citace`, `znění-fragment-cíl`.
- Consolidated wording is informative ("informativní znění"), so a text-level finding is a
  candidate for review, not a verdict.

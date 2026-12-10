# e-Sbírka open-data dumps in lawcheck-cz – schema notes

All four big dumps have the same envelope: one JSON object with exactly one key `"položky"` (JSON-LD `@graph`) whose value is a flat array of items. Items use `"typ"` (`@type`) and `"iri"` (`@id`). Files are UTF-8, gzip, pretty-printed with `" : "` around colons, so they cannot be parsed line-by-line – stream with `json.JSONDecoder.raw_decode` on a growing buffer, or `ijson`.

| file | gz size | items | content |
|---|---|---|---|
| `002PravniAkt.json.gz` | 5.5 MB | 46,138 | legal acts + their wording versions |
| `003.json.gz` | 1.2 GB | – | wording fragments (consolidated text tree) |
| `007.json.gz` | 20 MB | 728,791 | consolidation links (amendment → changed fragment) |
| `008.json.gz` | 329 MB | ≈12.16 M | cross-references between provisions |

## Sentinels and date conventions
- `0000-00-00` in an IRI date slot = *as-published wording* (not consolidated).
- `3000-01-27` etc. = "effective date not yet known / conditional" (used with `vazba-konsolidační-účinnost-textem`).
- IRI date slot = date of the consolidated wording version, **not** the effective date of a change.

## IRI structure

Act: `esel-esb:eli/cz/sb/YYYY/N` – `sb`=Sbírka zákonů (`ul1`=Úřední list, `sm`=treaties, `eu`=EU acts under `eli/eu/...`). Wording version adds `/DATE`.

Fragment: `esel-esb:eli/cz/{sb}/{Y}/{N}/{DATE}/dokument/{path}[/frag_N]`, where `dokument` is the document root and `path` walks the tree:

| token | meaning |
|---|---|
| `norma` | normative text |
| `novela` | amending part of an amendment act |
| `prilohy/priloha_X` | annexes |
| `poznamkypodcarou/ppc_X` | footnotes (can carry `:2` sub-suffix) |
| `prefix`, `postfix` | boilerplate parts |
| `cast_C` | part |
| `hlava_H` | chapter |
| `dil_D` | division |
| `oddil_O` | section |
| `pododdil_` | subsection |
| `par_X` | § article |
| `odst_Y` | paragraph (Absatz) |
| `pism_Z` | letter |
| `bod_B` | point |
| `frag_N` | technical fragment id (fallback when no citation path exists) |

Other IRI namespaces: `esel-esb:právní-akt-odkaz/<id>`, `esel-esb:právní-akt-fragment/<id>`, `esel-esb:právní-akt-komentář-fragmentu/<id>`, `esel-esb:cis-esb-*/položka/<CODE>` (code lists).

## 002 – legal acts
Item keys: `typ`, `iri`, `akt-číslo-předpisu` str, `akt-rok-předpisu` int, `akt-sbírka-kód` str, `akt-citace` str ("8/1918 Sb."), `akt-název-vyhlášený` str, `akt-iri`, `akt-kód` ("SB-1918-00008"), `znění-base-id` int, `právní-akt-znění-první`/`-poslední` `{iri}`, `právní-akt-znění` list of current wording versions, `právní-akt-znění-předchozí` list of superseded versions. Each version: `iri`, `znění-dokument-id` int, `datum-čas-poslední-změny` timestamp, `cis-esb-stav-vyhlášení-aktu` `{iri}`, `cis-esb-stav-vyhlášení-aktu-položka` str.
Status codes: `PUBLIKOV` (published), `DEPUBLIK` (de-published, historical), `DALSINOV` (further amendment), `STORNO` (cancelled), `PREDOPRAV` (pre-proceedings).

## 003 – wording fragments
20 keys per item: `typ`, `iri`, `znění-fragment-id` int, `znění-fragment-předek` `{iri}`|null, `znění-fragment-citace`, `znění-fragment-citace-text`, `znění-fragment-označení-uzlu`/`-text`, `znění-fragment-eli` (relative ELI path), `znění-fragment-url`, `znění-fragment-hierarchie`, `znění-fragment-hierarchie-hex`, `znění-fragment-odlišná-účinnost` date|null (~34 % in sample), `znění-fragment-vybrané-od`/`-do`, `znění-dokument-id` int, `právní-akt-fragment` `{iri, fragment-id}`, `právní-akt-odkaz` list of `{iri, odkaz-id}` → joins to 008, `právní-akt-komentář-fragmentu` list of `{iri}`.

## 007 – consolidation links (amendment instructions)
Item: `typ`, `iri`, `vazba-konsolidační-id` int, **`vazba-konsolidační-účinnost-od`** str date, `cis-esb-typ-novelizační-instrukce` + `-položka`, `znění-fragment-novela` `{iri, znění-dokument-id}`, `znění-fragment-zdroj`|null (old text; null for insertions), `znění-fragment-cíl`|null (new text; null for deletions), `vazba-konsolidační-konflikt` (null in this dump), `vazba-konsolidační-účinnost-textem` (11 items; effective date bound to an EU regulation).
Instruction codes: `UPRAVUJE` 455,187; `ZRUSCAST` 130,671; `VKLADA` 124,812; `ZRUSPRED` 14,078; `OPRAVRED` 1,802; `ZAMENUJE` 1,624; `PRECISLUJE` 617.

## 008 – cross-references
Item: `typ`, `iri`, `odkaz-id` int, `odkaz-base-id` int + `odkaz-base-iri`, `odkaz-citace-cíl` str, `odkaz-je-externí` bool (only 20 true), `odkaz-je-statický` bool, **`odkaz-vyžaduje-revizi`** bool (4,366,653 true), `cis-esb-typ-vazba-odkazu` + `-položka`, `cis-esb-typ-externí-odkaz` + `-položka`, `znění-cíl-dokument-id` int, `znění-fragment-cíl` list of `{iri, znění-dokument-id, kotva}`, `znění-fragment-zdroj` `{iri, znění-dokument-id}`, `odkaz-adresa-url` str|null.
Binding types: `INTUSTAN` (same act), `JINEUSTAN` (provision of another act), `JINYPRED` (another act as a whole), `PROVADECI` (implementing regulation), `POZNAMKA` (footnote), `PREDPEU` (EU/foreign act).
**`odkaz-vyžaduje-revizi`** = e-Sbírka's own flag that machine resolution of the reference is uncertain and a human must check it – *not* a claim that the target is invalid, so do not treat it as a broken-reference signal by itself.

## Derived files
- `act_last_state.json` – 46,138 entries `act IRI → last declaration status` (all `PUBLIKOV`).
- `refs_suspicious.jsonl.gz` – 4,368,998 compact records `{id, src, cit, typ, rev, ext, tgt, url}`.
- `refs_to_repealed.json` – 193 quadruples `[odkaz-id, source IRI, target IRI, citation]`.

# Nálezy / Findings

Experimentální výsledky k 2026-12-10, e-Sbírka otevřená data (snapshot 2026-12-09).
An experiment, V1: the official Collection of Laws is authoritative and this is informative only.

## Čísla o datech / Data

| Co | Hodnota |
|---|---|
| Právní akty v e-Sbírce | 46 138 |
| Odkazy mezi ustanoveními (008) | 12 162 869 |
| Z toho e-Sbírka označuje `odkaz-vyžaduje-revizi` | 4 366 113 |
| Konsolidační (novelizační) vazby (007) | 728 791 |
| Odkazů na celý akt (`JINYPRED`) | 4 043 582 |

`odkaz-vyžaduje-revizi` is e-Sbírka's own curation flag ("machine resolution uncertain,
a human must check"), **not** a verdict that the reference is invalid.

## Časové kontroly / Temporal checks

| Kontrola | Výsledek |
|---|---|
| Odkaz na ustanovení, které už bylo zrušeno (fragment-level, s datem účinnosti) | **0** |
| Odkaz do aktu, který v době znění už skončil (metadata datum zrušení / účinnosti do) | **0** |

Caveat: fragment-level repeals are only 271 of 144 749 repeal instructions; most repeal whole acts.

## Prázdné cíle odkazů / Empty-target references

- 13 204 interních odkazů bez cíle celkově; **1 425** (deduplikovaných) z aktuálního znění svého aktu.
- Ověřeno ručně proti zakonyprolidi.cz: vzorek 38 + dalších 120 (aktů z roku 2000+).
- Souhrn 120: **5 skutečně rozbitých** (4,2 %, všechny typu „zastaralé": cíl existoval, později byl zrušen –
  např. 183/2006 § 184h odst. 5, 74/2015 § 4, 501/2002 § 70, 48/1997 § 45a, 172/1997 § 1a),
  17 × cíl uveden zkratkou/krátkým názvem/opisem, 27 × číslo aktu v poznámce nebo preambuli,
  67 × mezera v propojení (cíl existuje, e-Sbírka jej nesvázala), 4 nerozhodnuto.
- Striktně „neexistoval a nikdy neexistoval": 0/120 → 95% horní mez ~3 % (se vzorkem 38: ~2,3 %).
  Počítáme-li i zastaralé odkazy: 5/120 → horní mez ~9,5 % (spojeně 5/158: ~7,2 %).
- Závěr: prázdné cíle jsou převážně mezery v propojení e-Sbírky, ne chyby v zákonech; malý vzorek neumí
  systematickou chybu vyloučit.

### Úplná kontrola existence cílů odkazů / Full target-existence pass

Všech 12,16 M odkazů → 3 664 117 různých cílových fragmentů, z toho 3 658 895 nalezeno
v dumpu ustanovení (29,04 M fragmentů), 5 222 visutých cílů, 0 chybějících cílových dokumentů.

| Kategorie visutých cílů | Počet |
|---|---|
| Akty EU (`eli/eu/...`) – nejsou součástí českého korpusu | 5 105 |
| České – ustanovení v budoucích/neurčených zněních, dosud nezveřejněno v e-Sbírce | 94 |
| České – odkaz na celý dokument; všech 14 aktů existuje v 002, v 003 pro ně zatím nejsou fragmenty | 23 |

Závěr: **žádný odkaz na ustanovení, které by v dnešním českém právu mělo existovat, není visutý.**
Všechny problémy jsou buď mimo český korpus (EU), nebo jde o dosud nezveřejněný budoucí obsah.

## Textové kontroly / Text checks

Plný běh na opraveném streamovacím parseru: 29,04 M fragmentů, z toho 5,70 M v aktuálním znění
(`scripts/10_text_checks.py`, výstup `out/full/`).

| Třída | Nálezů | Úroveň |
|---|---|---|
| Opakovaná slova | 0 | 177 surových shod byly legitimní spojení římských číslic („II II.") |
| Nemožná data | 0 | |
| Obrácené rozsahy dat | 0 | |
| `§ 0` / `odst. 0` | 1 | high (odst_0 v příloze, 38/2019 Sb. m. s.) |
| Číslování (mezery a duplicity) | 3 796 | 32 medium (duplicitní §), 3 764 low (mezery) |
| Použití před definicí | 0 | |

Limit: v 003 nese většina fragmentů jen krátký nadpis („§ 5."), ne plný text, takže textové
kontroly mají tenký podklad – je to limit dat, ne nutně selhání detektorů. Duplicitní § (medium)
stojí za pohled (např. 1985/133 má § 39 dvakrát, 1977/102 § 8 dvakrát).

## Hlubší kontrola 42 nerozpoznaných interních odkazů / Deep check of 42 unresolved internal refs

Vzorek omezený na INTUSTAN odkazy s prázdným cílem, u nichž citované § nebylo v žádném znění aktu nalezeno.
Verdikty: (a) skutečně rozbitý odkaz, (b) zastaralý (cíl byl dříve zrušen), (c) dopředný odkaz, (d) mezera v propojení, (e) nerozhodnuto.

| Verdikt | Počet |
|---|---|
| (a) skutečně rozbitý | **7** |
| (b) zastaralý | 12 |
| (d) mezera v propojení | 6 |
| (e) nerozhodnuto | 17 |

### Nález: § 193 zákona č. 183/2006 Sb. (stavební zákon)

Zmocňovací výčet v § 193 odkazuje na § 161a odst. 7 a § 184c odst. 3, § 184e odst. 6,
§ 184f odst. 5, § 184g odst. 5, § 184h odst. 5, § 184i odst. 4. Ostatní položky téhož výčtu
(§ 94c, 94l, 94p, 96a, 122a, 162…) existují.

Nezávislé ověření (zakonyprolidi.cz, mze.gov.cz, e-Sbírka SPARQL) nález upravilo: ustanovení
**existovala** (§ 161a „Národní geoportál územního plánování", § 184c „Elektronické úkony",
§ 184e–184i evidence a informační systémy; § 184h odst. 5 je doloženo), ale byla později
ze zákona odstraněna, zatímco § 193 je dál cituje. V závěrečném znění se tělo zákona přesouvá
z § 184b rovnou na § 184j a tato ustanovení se vyskytují už jen uvnitř § 193 – jde tedy
o skutečné visuté odkazy (dangling references), ne o odkazy na nikdy neexistující ustanovení.
e-Sbírka nemá na úrovni odstavců záznam o jejich vložení/odstranění (bloková novelizační
instrukce se v 007 neprojeví), takže přesná novela nebyla dohledatelná.

### Živé vs. mrtvé zastaralé odkazy / Live vs. moot stale references

All 12 stale references were re-checked against today's wording (zakonyprolidi.cz):

| Verdikt | Počet | Příklad |
|---|---|---|
| **Živá vada dnes** | **3** | § 8f odst. 1 nařízení vlády č. 245/2004 Sb. stále odkazuje na § 2 (zrušen k 2012-08-01) |
| Mrtvé (odkazující předpis byl mezitím zrušen) | 9 | 40/1964 Sb. (§ 858 odst. 1 → § 355, § 372) zrušen 2014; 109/1964, 13/1985 zrušeny 1992; 114/1988 2012; 393/1991 1994 |

Pattern: the stale references were never repaired while the act was in force - in every case the text still cites the repealed provision in the act's last version. The three live ones are limited in impact (§ 2 only defined terms; the reductions still refer to § 5-8, which exist), but they are genuine broken references in current law.

Metodická výhrada: fragmentový strom posledního znění bývá jen částečný (např. 148/1998: 4 %
cest, 328/1999: 14 %), takže rozhodující jsou jen datované vazby v 007 nebo existence dnes.

## Co formalizace nezachytí

Viz [method.md](method.md): neurčité pojmy („přiměřený", „zpravidla", „bez zbytečného odkladu")
zůstávají v modelu jako neinterpretované predikáty; nástroj kontroluje existenci ustanovení,
graf odkazů, časovou platnost a strukturu, ne výklad soudce.

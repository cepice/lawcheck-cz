# Ústavní soud jako základ pravdy / Constitutional Court as ground truth

Research z 2026-12-10. Cíl: použít derogace Ústavního soudu jako nezávislý zdroj
„toto ustanovení bylo zrušeno" pro kontrolu visutých odkazů.

## Kde jsou rozhodnutí
- **NALUS** https://nalus.usoud.cz - jen HTML, bez API a bez hromadného exportu. Text nálezu je
  v hidden poli `docContentHidden` (RTF/TeX-like markup, cp1250 escapes) - parsovatelný, ale ošklivý.
- **usoud.cz** - jen odkazy do NALUS a PDF Sbírky nálezů.
- **data.gov.cz** - žádný dataset rozhodnutí ÚS nalezen.
- **Nejlepší strojově čitelný zdroj je sama e-Sbírka**: 717 nálezů ÚS je běžných aktů Sbírky
  (`esel-esb:eli/cz/sb/YYYY/N`), plný text v 003, strukturované instrukce v 007.
  Pokrytí je ale tenké: 153 ze 717 aktů má nějakou instrukci, jen 77 má `ZRUSCAST` (277 instrukcí).

## Jak vypadá derogace ve výroku
- plné zrušení: `§ 50 odst. 2 až 6, § 51a a § 75 písm. e) ... zákona č. 111/2006 Sb. ... se ruší dnem vyhlášení nálezu`
- částečné (slovní): `§ 4 ve slovech "pro soudce 121 685 Kč" zákona č. 236/1995 Sb. ... se ruší`
- odložený účinek: `... se uplynutím dne 31. prosince 2023 zrušují` (Pl. ÚS 22/22)
- `pozbývá platnosti` u nařízení vlády / vyhlášky
- podmíněné nálezy (`vyslovení neústavnosti`) nic neruší hned; odklad vykonatelnosti bývá
  samostatné usnesení (jiný dokument NALUS), takže se musí joinovat zvlášť
- erratum: `Sdělení ... o opravě chyby v nálezu` (např. 30/2026 Sb. opravuje 14/2026)

## Úskalí při napojování na e-Sbírku
- částečné derogace („ve slovech ...") nemají fragment - evidovat jako částečné s citovaným textem
- rozsahy `odst. 2 až 6` rozvinout; `§ 5a` není `§ 5`
- derogace, které nikdy nenabyly účinnosti (odložené datum, ustanovení mezitím novelizováno)
- zrušeno a znovu vloženo - odkaz je rozbitý jen v intervalu
- odklad vykonatelnosti - do data se odkaz nemá hlásit
- zrušené novelizační zákony (např. Pl. ÚS 11/25 na 417/2024 Sb.) míří do `/novela/` cesty
- errata mění výrok; různé verze znění v cílových IRIs 007

## Doporučený postup
1. Nejmenší krok (1 den): 20 recentních derogací z NALUS (2024-2026) ručně přepsat
   (akt, ustanovení, citovaná slova, datum účinnosti) a zkontrolovat v 008 odkazy, které po
   datu derogace dál citují zrušený fragment.
2. Střední: parser výroků nad 717 nálezy ÚS (80-90 % automaticky), validace proti 277 `ZRUSCAST`
   v 007.
3. Plné: napojit jako pravidlo do `formal/rules.py`.


## Výsledky pilotu / Pilot results (2026-12-10)

36 nálezů/usnesení z NALUS, 16 ručně ověřených derogací, spojeno proti místním dumpům:

- **Spojení funguje pro derogace celých odstavců/paragrafů**: (akt, cesta uzlu, datum účinnosti) sedí
  přesně mezi výrokem v NALUS a vazbou `ZRUSCAST` v 007 (nález jako `novela`, `účinnost-od` = datum derogace).
- **Čistý příklad**: 289/2024 (Pl. ÚS 39/21) – 17 zrušených uzlů, 985 odkazů do nich celkem,
  ale **0 odkazů ze znění datovaného po 2024-10-01** (pozdější znění aktu v 008 jsou). Kontrola
  tedy rozlišuje, není prázdná.
- **Spojitelných čistě je asi třetina**: z 16 derogací má 11 nějakou instrukci v 007, ale jen 4 jsou
  `ZRUSCAST`; zbytek je `UPRAVUJE` (slovní/odstavcové úpravy). U 427/2024 v 007 instrukce chybí úplně.
- **Otevřené kandidáty**: 160/2023 a 49/2021 – 68 odkazů ze znění po derogaci (56 různých cílů). Dodatečná
  kontrola: všech 56 cílových IRI v 003 existuje, žádný není visutý IRI. Kontrola je ale jen na úrovni uzlů
  (potomci nenesou text), takže jestli zrušená slova skutečně zmizela, nerozhodne – je potřeba kontrola
  listů. Počty potomků naznačují neúplné odstranění: 128/2000 § 73 odst. 1 spadl po 2024-01-01 ze 3 na 1,
  zatímco 247/1995 § 48 má 5 potomků v každém znění i po 49/2021 (možné znovuvložení nebo derogace
  nepromítnutá do konsolidovaného znění).

Blokery: slovní derogace („ve slovech…") nemají vlastní fragment; `ZRUSCAST` ≠ derogace;
uzly přežívají; odložená účinnost (používat `účinnost-od` z 007, ne datum nálezu); NALUS je HTML v cp1250.
Lepší textový zdroj výroků: samotná e-Sbírka (618+ nálezů je běžných aktů Sbírky v 003).

## Testovací příklady
| nález | Sbírka | zrušeno |
|---|---|---|
| Pl. ÚS 39/21 | 289/2024 | 111/2006 § 50/2-6, § 51a, § 75 písm. e) ve slovech; úč. 1. 10. 2024 |
| Pl. ÚS 22/22 | 160/2023 | 128/2000 § 73/1, § 134/3, § 153/1; 129/2000 § 48/1, § 98; 131/2000 § 54/1, § 87/4; NV 318/2017; úč. 1. 1. 2024 |
| Pl. ÚS 44/17 | 49/2021 | 247/1995 § 48, § 49/1 b-d, /3 b-d, /4, § 50/1-3, § 51; úč. 11. 2. 2021 |
| Pl. ÚS 98/20 | 206/2021 | 40/2009 § 289/3 ve slovech; NV 455/2009 § 2 + příloha 2; úč. 26. 5. 2021 |
| Pl. ÚS 19/25 | 430/2025 | 236/1995 § 4 ve slovech "pro soudce 121 685 Kč" |

# Metoda / Method

Oficiální Sbírka zákonů je závazná. Tento dokument popisuje, jak lawcheck-cz ke svým nálezům dochází; výstupy jsou pouze informativní. Katalog chyb je v docs/taxonomy.md, formát dat v docs/schema.md.

The official Collection of Laws is authoritative. This document describes how lawcheck-cz reaches its findings; the output is informative only. The error catalogue is in docs/taxonomy.md, the data format in docs/schema.md.

## 1. Zdroje dat / Data sources

- **e-Sbírka open data** (MV ČR): https://opendata.eselpoint.cz/datove-sady-esbirka/ – dumps 002 (zákony / acts), 003 (znění po fragmentech / wording fragments), 007 (konsolidační vazby / consolidation links), 008 (odkazy / cross-references).
- **SPARQL endpoint**: https://opendata.eselpoint.cz/sparql – pro cílené dotazy bez stahování velkých souborů.
- **Ústavní soud, NALUS**: https://nalus.usoud.cz – nálezy a usnesení jako terén pro kontrolu odkazů na zrušená ustanovení.
- **Zákony pro lidi**: https://www.zakonyprolidi.cz – křížová kontrola, ne zdroj pravdy.
- **data.gov.cz** – katalog dalších českých otevřených dat.

Rozsah: zhruba 46 tisíc právních aktů, kolem 12,16 milionu odkazů mezi ustanoveními a 728 791 konsolidačních vazeb.

Dumps jsou JSON s jediným klíčem "položky" a velkým polem položek; 003 je cca 1,2 GB, proto se streamuje přes json.JSONDecoder.raw_decode nad rostoucím bufferem, ne načtením celého souboru.

## 2. Potrubí / Pipeline

1. **Data** – stažení a příprava dumpů.
2. **Graf odkazů** – z 008 vzniknou hrany zdroj → cíl; z 007 časová osa změn cíle.
3. **Časové kontroly** – odkaz se vyhodnocuje k datu.
4. **Textové kontroly** – nad textem fragmentů z 003.
5. **Ověření** – každý kandidát se dohledá v 003 a porovná s oficiálním textem.

Skripty v scripts/ odpovídají krokům: 01_refs.py (statistiky 008), 03_stream_fragments.py (stream 003 a textové kontroly), 04_dangling.py (odkazy bez existujícího cíle), 05_verify_reports.py (filtr na poslední znění zákona). Vše standardní knihovna, spouští se s python -X utf8 kvůli UTF-8 na Windows.

## 3. Třídy kontrol / Check classes

Každá kontrola má v taxonomy.md ID; tady je její podstata a hlavní pasti na falešné poplachy.

### 3.1 Odkazy do zrušených ustanovení (R1, R6)

Cíl existoval, ale k datu D byl zrušen (ZRUSCAST/ZRUSPRED nebo zrušení celého zákona), a odkazující text je k D stále účinný.

Pasti: přechodná ustanovení legitimně citují zrušené zákony pro minulé vztahy; historické znění k minulému datu je v pořádku; odložená vykonatelnost nálezu ÚS; změny IRI. Vždy porovnávat ke stejnému D a vyjímat přechodná/zrušovací ustanovení. Příklad: obchodní zákoník (513/1991 Sb.) zrušený § 3080 občanského zákoníku (89/2012 Sb.) od 2014, přesto na něj dlouho odkazovaly zvláštní zákony.

Dosavadní výsledek: 0 odkazů do už zrušených ustanovení; 0 odkazů na už ukončené zákony (ověřují se data účinnosti).

### 3.2 Odkazy na neexistující cíl (R2, R4, R12, R18)

Cílový fragment nebo dílčí jednotka (§, odst., písm., bod) neexistuje v žádné verzi, nebo rozsah ("§ 5 až 7") obsahuje chybějící člen.

Pasti: parsování ("§ 5a" jako § 5 + "a", "písm. b) bod 3"), písmena vs čísla u "písm.", "věta druhá" často není samostatný fragment. Nejdřív zkusit obě interpretace. Nejsilnější signál je nesoulad textu odkazu a cílového IRI (R18).

Dosavadní výsledek: 13 204 interních odkazů s prázdným cílem, z toho 1 488 z posledního znění jejich zákona – v ověřování. Prázdný cíl může být chyba odkazu i artefakt zpracování, proto se ověřuje ručně. e-Sbírka sama označuje 4,37 milionu odkazů příznakem odkaz-vyžaduje-revizi – to je kurátorský příznak nejistoty, ne verdikt neplatnosti.

### 3.3 Časové a strukturní kontroly (S1–S16)

Novelizační instrukce míří na neexistující ustanovení, účinnost novely je před účinností zákona, datum účinnosti před vyhlášením, dvě novely mění totéž k témuž datu konfliktně, vkládá se existující "§ 5a", zrušuje se už zrušené.

Pasti: přesná sémantika typů instrukcí (UPRAVUJE, ZRUSCAST, VKLADA, ZRUSPRED, OPRAVRED, ZAMENUJE, PRECISLUJE) se musí ověřit v manuálu; přečíslování může být záměrné; OPRAVRED je i oficiální erratum.

### 3.4 Textové kontroly (T1, T2, T4)

Opakovaná slova (T1), nemožná data jako 31. dubna nebo 29. února v nepřestupném roce (T2), už propadlá lhůta v okamžiku vyhlášení (T4).

Pasti: "se se" je často správně ("se seznamem"), "a a" může být výčet; u dat pozor na rozsahy ("od 1. 1. do 31. 12.") a na citace cizí chyby; u propadlých lhůt jde často o přechodná ustanovení. T2 je nejlevnější a nejpřesnější kontrola; T1 vyžaduje whitelist českých homografů.

Dosavadní výsledek: běží.

### 3.5 Sémantické kontroly (R10, T10, T15, T18)

Odkaz se rozřeší, ale míří na jiný obsah; definovaný pojem se používá v jiném významu; nadpis neodpovídá obsahu. Heuristické, jen do fronty k ručnímu posouzení, nikdy jako automatická chyba.

## 4. Ověřování nálezů / How findings are verified

1. Kandidát z automatické kontroly se dohledá v 003 (existuje cílový fragment v některé verzi?).
2. U prázdných cílů se kandidát omezí na poslední znění jeho zákona (05_verify_reports.py) – starší znění už nemusí být aktuální.
3. Porovná se s oficiálním textem (Sbírka zákonů) a podle potřeby s NALUS, Zákony pro lidi nebo e-Sbírkou.
4. Nález se uloží s ID kontroly, zákonem, cestou k ustanovení, datem "as-of", zdrojem (text/odkaz/ÚS), ukázkou a mírou jistoty. Nález bez data a zdroje se nepublikuje.

Nula nálezů neznamená nepřítomnost chyb, jen nepřítomnost nálezů při daných pravidlech. Identifikátory fragmentů se mohou měnit, proto se nálezy váží na zákon, ustanovení a datum.

## 5. Co formalizace nezachytí / What formalization cannot capture

Legislativa často pracuje s vágními, obecnými nebo otevřenými pojmy: "přiměřený", "zpravidla", "bez zbytečného odkladu", "blízká osoba" definovaná odkazem na jiný zákon, nebo pojmy, které jsou výslovně ponechané judikatuře. Formální model proto nemá těmto pojmům přiřazovat konkrétní význam, jinak by jen skrýval nejistotu, kterou text právem obsahuje.

Držet formalizaci v souladu s takovým textem jde jen po vrstvách: kontrolovatelná kostra (existence ustanovení, graf odkazů, časová platnost, data účinnosti, číslování, aritmetika dat, strukturální omezení) se formalizuje přesně; vágní pojmy zůstávají jako typované, ale neinterpretované predikáty nebo neprůhledné konstanty. Nástroj tak umí ověřit konzistenci odkazů a struktury, ne to, zda by soudce řekl, že něco je "přiměřené".

Legislation often uses vague, general or open-ended terms: "přiměřený" (reasonable/proportionate), "zpravidla" (as a rule), "bez zbytečného odkladu" (without undue delay), "blízká osoba" (close person) defined by reference to another act, or terms explicitly left to case law. A formal model therefore must not silently assign these notions a concrete meaning – that would hide uncertainty the text legitimately contains.

Keeping a formalization in line with such text is only possible in layers: the checkable skeleton (existence of provisions, the reference graph, temporal validity, effective dates, numbering, date arithmetic, structural constraints) is formalized exactly; vague notions are kept as typed but uninterpreted predicates or opaque constants. The tool can thus check consistency of references and structure, not whether a judge would call something "přiměřené". This is exactly the V1 scope of the experiment.

## 6. Licence / License

Kód: MIT (viz LICENSE). Data: úřední díla jsou volná podle § 3 písm. a) zákona č. 121/2000 Sb.; podmínky zdroje ověřte před další distribucí. Code: MIT (see LICENSE). Data: official works are public domain under § 3(a) of Act No. 121/2000 Sb.; check the source's terms before redistributing.

# Czech-law error taxonomy for LawCheck.cz

Scope: formal, checkable defects in Czech legal texts (Sbírka zákonů and mezinárodní smlouvy) as represented in the e-Sbírka open data: acts (002), wording fragments (003), consolidation/amendment links (007, instruction types UPDATUJE / ZRUSCAST / VKLADA / ZRUSPRED / OPRAVRED / ZAMENUJE / PRECISLUJE with effective dates) and cross-references (008, source and target fragment IRIs, \`odkaz-vyžaduje-revizi\` flag). Inspired by dvns-law (dg996/dvns-law, Italian law in Lean 4), but the checks below are specific to Czech drafting practice.

Conventions

- **A** = act (e.g. 40/2009 Sb.), **F** = wording fragment IRI, **T** = plain text of a fragment, **D** = an "as-of" date, **L** = 007 link, **X** = 008 reference.
- "platnost" = the act is still part of the legal order; "účinnost" = it applies from a date. A repealed act loses platnost; an act can be platný but not yet účinný.
- Severity = legal impact (high = someone reading/writing law is misled), Confidence = certainty that the signal is a real defect.
- Fragment IRIs encode the hierarchy, e.g. \`.../norma/cast_1/par_3-odst_5\` (seen in e-Sbírka URLs). Parse those tokens, but verify the full scheme in the e-Sbírka open-data manual before relying on suffixes for "písm."/"bod".
- e-Sbírka consolidated wording is **informative** ("informativní znění"); the authoritative text is the announced Sbírka zákonů version. This matters for how confident a finding can be.

---

## 1. Cross-reference integrity (R) - driven by 008 + 007 + 003

### R1. Reference to a repealed provision
- **Definition:** the target fragment existed but was repealed (act ZRUSCAST/ZRUSPRED, or the whole act was repealed) at date D, and the citing text is still in force at D.
- **Detect:** for each X, resolve target F to its act and provision; walk 007 links with \`platnost-do\`/repeal instructions up to D; flag if target is gone but source F is valid at D. Also flag references to whole acts that were repealed (see R6).
- **False positives:** high. Transitional provisions (přechodná ustanovení) legitimately cite repealed acts for past facts; historical wording (as-of D in the past) is fine; delayed ÚS derogation (P8); re-publication under a new IRI. Always compare at the same D and exempt "přechodná/zrušovací" sections.
- **Example:** after 1. 1. 2014 the obchodní zákoník (513/1991 Sb.) was repealed by § 3080 občanského zákoníku (89/2012 Sb.), yet many special acts kept citing it for years. The same happened to 101/2000 Sb. (ochrana osobních údajů), repealed by 110/2019 Sb.

### R2. Reference to a provision that never existed
- **Definition:** the target IRI/text cannot be resolved to any fragment of the cited act (no § 7, no odst. 4, no písm. c)), at any date.
- **Detect:** resolve the citation string (e.g. "§ 7 odst. 4 písm. c) zákona č. X/Y Sb.") to the act's fragment tree; if the node is absent from all versions, flag. Also catch wrong act number/year (R7).
- **False positives:** medium. Can be caused by a wrong year/number that resolves to another existing act (bad!) or by parsing errors ("§ 5a" split into § 5 + "a", "odst. 2 písm. b) bod 3"). Check both interpretations before flagging.
- **Example:** synthetic: "§ 18a odst. 3 zákona č. 586/1992 Sb." where § 18a has only 2 paragraphs. The class is real; I have no verified published instance to cite.

### R3. Reference to a provision annulled by the Constitutional Court (Ústavní soud)
- **Definition:** the target was annulled by a nález (derogační výrok), possibly with postponed effect, and the citing text still refers to it after the annulment takes effect.
- **Detect:** parse the operative part (výrok) of ÚS nálezy (see G1) into (act, provision, part, effective date); match against 008 targets. Also use the "zrušeno" annotation in e-Sbírka if the annulment is represented in 007 (possibly as ZRUSPRED - verify in the manual).
- **False positives:** medium-high. ÚS often annuls only "slova" or one sentence, or postpones effect ("odložení vykonatelnosti"); the provision stays applicable to past relations. Partial annulment must not mark the whole § as dead. Also nálezy with "pro futuro" wording differ from immediate ones.
- **Example:** Pl. ÚS annulled part of § 289 odst. 2 trestního zákoníku (40/2009 Sb.) that empowered the government to define "množství větší než malé" (usoud.cz, 2020s). Sdělení ÚS č. 4/2023 Sb. in e-Sbírka records the annulment of "§ 14b odst. 1 písm. a) až c)" by Pl. ÚS 38/17, published as 149/2020 Sb.

### R4. Reference to a non-existent sub-unit of an existing provision
- **Definition:** § exists but "odst. N", "písm. x)" or "bod N" cited does not.
- **Detect:** parse citation into a path (§, odst., písm., bod, věta); resolve each level in F's structure; flag at the first missing level. Report which level is missing.
- **False positives:** medium. "Písm." can be letters or numbers depending on the act's style; some acts use "body" where others use "písmena"; "věta druhá" is often not a separate fragment. Only flag when the level's convention is unambiguous.
- **Example:** "§ 11 odst. 2 písm. d)" where § 11 odst. 2 has only a)-c). Common in badly amended acts; no verified instance cited.

### R5. Dangling reference after renumbering (PRECISLUJE)
- **Definition:** an amendment renumbered provisions and a reference still points to the old number.
- **Detect:** for each PRECISLUJE link, build a renumbering map (old → new); search 008 targets created before the link for old IRIs, and references text mentioning the old number after the renumbering date.
- **False positives:** medium. Renumbering may be intentional partial, and references in transitional provisions may deliberately point to the old numbering. Verify by date and by text.
- **Example:** class known from large recodifications (e.g. občanský zákoník 89/2012 Sb. renumbered most private-law references); no specific residual error cited here.

### R6. Reference to a whole act that was repealed
- **Definition:** citation is "zákon č. X/Y Sb." (or a short title) with no provision, and the act is repealed at D.
- **Detect:** resolve act-level target; check act-level repeal (007 ZRUSPRED on the act) at D.
- **False positives:** high. Very common and often intentional in historical/transitional text and in implementing regulations that were themselves repealed. Exempt if the citing act is also repealed or the section is transitional.
- **Example:** references to "zákon č. 513/1991 Sb." after 2014 (see R1).

### R7. Wrong act cited (number/year/name typo)
- **Definition:** the citation points to a different act than the intended one: wrong číslo or rok ("č. 40/2009" vs "č. 140/2009"), or a short title that belongs to another act.
- **Detect:** (a) target IRI resolves to a real act, but the citation text (number) differs from the IRI's act - a text-vs-link mismatch (T18); (b) the act exists and the cited provision exists, but the short title in the surrounding sentence names a different act; (c) year/number combination doesn't exist in the Sbírka.
- **False positives:** medium-low for (a)/(c), high for (b) if you use fuzzy title matching.
- **Example:** classic "č. 99/1963 Sb." (OSŘ) vs "č. 99/1961" style slips; no verified instance cited.

### R8. "ve znění pozdějších předpisů" / "v platném znění" reference
- **Definition:** a citation that delegates to an open-ended set of later amendments instead of a specific wording; may be (a) legitimate convention, (b) ambiguous, (c) broken if the act was later replaced by a recodification.
- **Detect:** regex \`ve znění pozdějších předpisů|v platném znění|ve znění pozdějších právních předpisů\`; check whether the cited act still exists at D and whether the formula is used in a context where a precise číslo is required (e.g. in a defining provision or a tax rate). Also flag "ve znění pozdějších předpisů" combined with a provision number, which is unusual.
- **False positives:** high for mere presence (it is standard in many contexts); only flag when the act is repealed/replaced or when a version-specific reference is legally needed.
- **Example:** ubiquitous formula; not an error by itself. It becomes an error when the cited act is a repealed predecessor (R6).

### R9. Time-bomb reference (temporary/sunset provision)
- **Definition:** reference is valid today but will point to a provision that expires or is repealed at a known future date (temporary provision "po dobu ...", "do ...", sunset clause, or an amendment already scheduled).
- **Detect:** for target F, look for 007 links with a future \`platnost-do\`/repeal date or a text pattern \`po dobu|do \d+\. \d+\. \d{4}|pozbývá účinnosti\`; flag X whose source F has no matching expiry and outlives the target.
- **False positives:** medium. Temporary provisions are often deliberately referenced by equally temporary provisions. Compare the source's own expiry date; only flag if source outlives target.
- **Example:** COVID-era acts (e.g. 258/2000 Sb. amendments, 94/2021 Sb.) created many date-bound provisions referenced elsewhere; a systematic scan of future expiries is a good first task.

### R10. Reference resolves but is semantically stale
- **Definition:** target exists, but the provision's subject matter changed (e.g. renumbered or rewritten) so the reference now points to something unrelated.
- **Detect:** compare the text around the citation (keywords, defined terms) with target F's heading/first sentence; flag low lexical overlap, or when the target's title changed after the source's last amendment.
- **False positives:** high (heuristics). Use as a review candidate only, never as an automatic error.
- **Example:** after a recodification, an old "§ 5" in a special act may now be a definitions section instead of a duty. No verified instance cited.

### R11. Self or circular reference
- **Definition:** provision cites itself, or A→B→A (or longer cycle) in a way that makes interpretation impossible.
- **Detect:** build a graph from 008; detect self-loops and cycles restricted to the same act and same date. Cycles across acts are common and legal (mutual references), so only flag self-loops and short cycles within one section.
- **False positives:** medium-high. Mutual references are normal in Czech law (e.g. správní řád and special acts). Only flag if both ends are alive and the cycle has no base case.
- **Example:** "§ 5 odst. 2 se použije přiměřeně podle § 5 odst. 2" - synthetic.

### R12. Inconsistent range reference
- **Definition:** "§ 5 až 7", "§ 5 odst. 1 až 3", "písm. a) až c)" where at least one member doesn't exist or the endpoints are reversed.
- **Detect:** expand ranges; resolve each element; flag missing members or start > end. Also flag ranges where a member was inserted later ("§ 5 až 6a").
- **False positives:** low-medium; mostly parsing ("až" also appears in normal prose).
- **Example:** synthetic: "§ 5 odst. 1 až 4" after odst. 4 was repealed.

### R13. Reference into a temporary provision without its time limit
- **Definition:** target is valid only for a period, but the source has no equivalent limit (a special case of R9).
- **Detect:** as R9, restricted to provisions containing \`po dobu|do ...\`.
- **False positives:** medium.

### R14. EU / treaty reference mismatch
- **Definition:** citation of an EU regulation/directive ("nařízení (EU) 2016/679", "směrnice 2006/123/ES") with wrong number/year, or a reference to an EU act that was repealed/replaced.
- **Detect:** regex for \`(nařízení|směrnice|rozhodnutí) \((EU|ES|EHS)\)? ?\d{4}/\d+\`; compare against EUR-Lex identifiers you have; check repeal status in EUR-Lex (G7).
- **False positives:** low for well-formed numbers; medium for informal citations ("nařízení o ochraně osobních údajů").
- **Example:** "nařízení (ES) č. 1907/2006" (REACH) is often cited correctly; typos in the year are the typical defect.

### R15. Short title vs act number mismatch
- **Definition:** "zákon o X" used as a legislative abbreviation but the "dále jen" definition points to a different act, or the abbreviation is redefined later.
- **Detect:** find \`(dále jen „([^“]+)“)\` pairs; map abbreviation to the preceding citation; flag if the same abbreviation is defined twice with different acts, or used before definition (see T7/P14).
- **False positives:** low-medium; "dále jen" can be legitimately re-used in different parts of a long act for different acts (bad style but not always an error).
- **Example:** "zákon o daních z příjmů" is a common abbreviation for 586/1992 Sb.; a mismatch occurs when a novela copies a paragraph from another act and keeps its abbreviation.

### R16. Amendment-internal reference ("čl. II" of the novela)
- **Definition:** a novela cites its own articles ("podle čl. II"), but the novela has no such article or the article was renumbered.
- **Detect:** parse the novela's own structure (ČÁST/ČLÁNEK) from its fragment tree; resolve internal references.
- **False positives:** low.
- **Example:** common in large "sběrné" novelas (e.g. hundreds of articles); a missing čl. is a real defect.

### R17. Duplicate reference in the same sentence
- **Definition:** the same target cited twice ("§ 5 odst. 2 a § 5 odst. 2").
- **Detect:** normalize and compare within a sentence.
- **False positives:** low; often just clumsy drafting, low severity.

### R18. Cross-reference text vs link target mismatch
- **Definition:** the visible text says one thing ("§ 5") and the 008 target IRI points to another ("§ 6") - a linking error in e-Sbírka itself or an author error.
- **Detect:** parse the citation string from T around the link's anchor text and compare with the target IRI path.
- **False positives:** low (this is a strong signal), but depends on anchor-text extraction quality.
- **Example:** synthetic; this is exactly the class the \`odkaz-vyžaduje-revizi\` flag (4.37 M of 12.16 M) likely catches, so use it as a prior.

---

## 2. Text-level checks (T) - driven by 003 text

### T1. Duplicate words
- **Definition:** same word repeated consecutively ("a a", "v v", "který který", "odst. odst."), excluding legitimate Czech cases (see P20).
- **Detect:** \`\b(\p{L}{1,})\s+\1\b\` with a whitelist: "se se" (e.g. "se seznamem" - different word!), "a a" can be legitimate in enumerations ("a, a"), "že že" in some clauses. Normalize Czech diacritics? No - keep exact.
- **False positives:** high if naive: "se se" is usually correct; "a a" may be a list conjunction; numerals ("2 2"). Only flag when the repeated token is a content word or a function word that cannot repeat (e.g. "který který", "v v").
- **Example:** class common in copied amendment text; synthetic: "stanoví v v § 5".

### T2. Impossible dates
- **Definition:** a calendar date that doesn't exist: 31 April, 31 June/September/November, 30 February, 29 February in a non-leap year, month 13, day 0 or 32.
- **Detect:** regex \`\d{1,2}\.\s?\d{1,2}\.\s?\d{4}\` (and \`\d{1,2}\.\s?(ledna|února|...)\s?\d{4}\`), validate with a date parser; also check "31. 12." in years with 365 days is fine, "31. 12. 2019" valid.
- **False positives:** very low. Beware of ranges ("od 1. 1. do 31. 12.") where you must pair endpoints, and of text like "31. 4." in a quotation of someone else's error.
- **Example:** no verified instance known to me; a synthetic occurrence would be "účinnosti dnem 31. 4. 2021".

### T3. Inverted or contradictory date range
- **Definition:** "od 1. 6. 2020 do 31. 5. 2020", "nejpozději do" with an earlier date than "počínaje", or účinnost before vyhlášení.
- **Detect:** pair \`od X do Y\`, \`X až Y\`, \`nejdříve X nejpozději Y\`; flag Y < X. Also compare act-level "datum vyhlášení" and "datum účinnosti" (see S3).
- **False positives:** low; beware of separate sentences and of ranges that are intentionally reversed in definitions of periods.
- **Example:** synthetic.

### T4. Expired term present at publication
- **Definition:** the act (or its wording at D) contains a date-based term already in the past ("do 31. 12. 2019") when it was published or when D is set, without being marked as historical/transitional.
- **Detect:** extract dates in \`do|nejpozději|nejdéle|po dobu ... do\`; compare with the act's vyhlášení and with D; flag if the term expired before the act's first účinnost, or before D in a currently effective wording.
- **False positives:** medium-high: transitional provisions routinely mention past dates (e.g. for tax periods, past deadlines, grandfathering). Restrict to provisions that regulate future conduct, not transitional ones.
- **Example:** a novela taking effect in 2021 whose text still says "do 31. 12. 2019" - commonly found in real consolidations; no verified instance cited.

### T5. Sunset without repeal
- **Definition:** a provision says "pozbývá účinnosti dnem X" but no later amendment actually repeals it (or the reverse: it was repealed earlier than X).
- **Detect:** find \`pozbývá účinnosti|platnosti dnem\`; compare with 007 repeal links and their dates.
- **False positives:** medium; the sunset may be implicit ("použije se do ...") or fulfilled by a codification act.
- **Example:** class; the e-Sbírka "upozornění na nezpracovanou novelu" (since 1. 11. 2025) indicates these gaps exist.

### T6. Inconsistent numbering
- **Definition:** duplicate § numbers, gaps in a sequence, out-of-order items (a), c), b)), duplicated odst., "§ 5a" followed by another "§ 5a", letter items skipping a letter without an insertion marker.
- **Detect:** parse the fragment tree per act/version; check monotonic ordering and uniqueness at each level; distinguish gaps created by repeal (legitimate, the number stays unused) from duplicate insertion (error).
- **False positives:** medium: repealed provisions leave gaps by design; letters can be skipped after repeal; some acts intentionally use "§ 5a" then "§ 5b". Only flag duplicates and out-of-order items.
- **Example:** duplicate "§ 5" after a VKLADA that inserted "§ 5" instead of "§ 5a" is the classic failure; no verified instance cited.

### T7. Definition used before being defined
- **Definition:** a defined term (or a "dále jen" abbreviation) appears in a binding provision before its definition, with no other act providing it.
- **Detect:** find definition blocks (\`pro účely tohoto zákona\`, \`rozumejí se\`, \`(dále jen „X“)\`); record first use vs definition position; check whether the term is defined in another act (e.g. "správní orgán" in 500/2004 Sb.) or is an ordinary legal term.
- **False positives:** high. Many terms are defined elsewhere in the legal order or are general legal concepts; a term can be used in the title before being defined; definitions can apply retrospectively to the whole act. Restrict to legislative abbreviations ("dále jen") and explicitly defined terms.
- **Example:** a "dále jen „zákon o zaměstnanosti“" abbreviation used in § 2 but introduced in § 5; synthetic.

### T8. Unused definition / undefined defined term
- **Definition:** a term is defined but never used, or used with a different capitalization/gender.
- **Detect:** definition list vs term occurrences after the definition.
- **False positives:** medium (definitions can be used only in footnotes or in other parts; a definition may exist for interpretation by courts).
- **Example:** class.

### T9. Circular definition
- **Definition:** A is defined by B and B by A; or a definition repeats the definiendum ("„dokument“ je dokument ...").
- **Detect:** build the definition graph within an act; find cycles; also flag definitions whose definiens contains the definiendum.
- **False positives:** medium (cross-act cycles are legal; only intra-act, same-section cycles are suspicious).
- **Example:** synthetic.

### T10. Defined term used with a different meaning
- **Definition:** the act defines "X" but uses "X" in a sense not matching the definition (often because a novela copied a concept from another act).
- **Detect:** LLM-assisted comparison of definition text vs uses in context; flag divergences for human review.
- **False positives:** very high (semantic). Review-only.

### T11. Grammatical mismatch in a cross-reference
- **Definition:** "odst. 2 a 4" where 4 doesn't exist; "písm. a) a b)" where b) doesn't exist; reference in singular to a plural provision; "§ 5 odst. 2 písm. b)" where the provision has no písm.
- **Detect:** parse conjunctions and ranges; resolve each member (overlaps R4/R12).
- **False positives:** low-medium; parsing of "a" as conjunction vs as item letter ("písm. a)" vs "písm. a) a b)") is the main risk.
- **Example:** synthetic: "§ 12 odst. 1 a 3" where § 12 has only odst. 1 and 2.

### T12. Numeric inconsistency
- **Definition:** sums that don't add up, percentages that exceed 100, "nejvýše 5" followed by a list of 6, "nejméně 3" with 2 items, "1 až 5" covering 4, thresholds that contradict each other.
- **Detect:** extract numeric constraints and lists; check arithmetic and monotonicity ("nejméně" ≤ "nejvýše").
- **False positives:** medium-high (different units, "až" meaning up to, currency, percents of different bases). Review-only unless arithmetic is explicit.
- **Example:** budget or tax tables in acts are a classic source; no verified instance cited.

### T13. Copy-paste duplicate text
- **Definition:** the same sentence/paragraph appears twice, often adjacent or in § N and § N+1.
- **Detect:** shingle/hash near-duplicates within an act, excluding boilerplate ("(1) ... se použije obdobně.").
- **False positives:** medium; boilerplate is legitimately repeated.
- **Example:** common after a novela inserts a provision that already existed.

### T14. Truncated text / missing word
- **Definition:** sentence ends mid-clause, missing "a", unbalanced parentheses/quotes, dangling "podle", "se", "který". 
- **Detect:** bracket/quote balance; sentence ending without punctuation; pattern \`(se|a|na|podle|který|která)\s*\.\s*$\` inside a fragment; comparison with the previous version (diff) where a word disappeared.
- **False positives:** medium; abbreviations and citations create odd endings. Compare with historical wording to confirm.
- **Example:** class.

### T15. Inconsistent terminology
- **Definition:** the same defined concept is called by different words ("zaměstnanec" vs "pracovník", "zdravotnické zařízení" vs "zdravotnické středisko") where the act defines one.
- **Detect:** glossary from definitions; find near-synonyms used in the same role; LLM/embedding similarity for review.
- **False positives:** high (deliberate distinctions). Review-only.
- **Example:** class.

### T16. "písm." vs "bod" confusion
- **Definition:** citing "písm. 3" or "bod b)" - wrong level type for that act's style.
- **Detect:** learn per act which levels use letters/numbers; flag type mismatch (also covered by R4).
- **False positives:** low-medium; conventions vary between acts.
- **Example:** synthetic.

### T17. Czech typographic/orthographic slips in legal text
- **Definition:** "č.č.", double spaces, missing space after "§", "5 odst.2", "č. 123/ 2000", wrong dash types, "Ústava" vs "ústavní".
- **Detect:** regex patterns; compare against aktualní convention (\`§ 5 odst. 2 písm. b)\`).
- **False positives:** medium (some are just formatting of the source XML); low severity.
- **Example:** class.

### T18. Heading vs content mismatch
- **Definition:** § heading (marginal title) says "Poplatník" but content regulates "Plátce"; ČÁST title doesn't match its provisions.
- **Detect:** compare heading with keywords in the first sentences; or compare the heading with the same section in the previous wording (renamed heading, unchanged text).
- **False positives:** HIGH - headings are often broad or historical. Review-only.
- **Example:** class.

### T19. Editorial leftovers
- **Definition:** "[...]", "–", "XX", "text", "§ §", footnote markers, "viz", "pozn.", "návrh" left in an enacted text.
- **Detect:** regex for placeholders and markers; check whether they exist in the announced version (some are legitimate in consolidated informative wording).
- **False positives:** medium (e-Sbírka may use markers for annulment or omission).
- **Example:** class.

### T20. "platnost" vs "účinnost" misuse
- **Definition:** text says "platí" when "účinný" is meant or vice versa; "nabývá platnosti dnem vyhlášení" (normal) vs "nabývá účinnosti dnem vyhlášení" (also normal) vs "od 1. 1. 2020" attached to the wrong verb.
- **Detect:** pattern analysis around \`platnosti|účinnosti|vyhlášení\`; compare with act metadata.
- **False positives:** medium-high; both formulations are common and legal.
- **Example:** class.

### T21. Numerical form inconsistency
- **Definition:** "pěti let" vs "5 let" in two places for the same period; "deset dnů" vs "10 dnů".
- **Detect:** normalize number words to values, compare within an act for the same quantity/context.
- **False positives:** high (different contexts). Low severity.
- **Example:** class.

---

## 3. Temporal and structural consistency (S) - driven by 007 + metadata

### S1. Amendment target doesn't exist
- **Definition:** an instruction (UPDATUJE/ZRUSCAST/VKLADA/ZAMENUJE) points to a provision that has no fragment at the instruction's effective date.
- **Detect:** resolve L's target F in the version valid just before the link's effective date; flag if missing.
- **False positives:** medium: target may exist under another IRI (renumbered, re-publication), or the instruction may be conditional/transitional. Resolve by number, not only IRI.
- **Example:** the classic "novela mění § 5, který už byl zrušen" - common after big recodifications; no verified instance cited.

### S2. Amendment effective before parent act effective
- **Definition:** link's účinnost < act's first účinnost.
- **Detect:** compare dates.
- **False positives:** low; but acts with staged effectiveness ("účinnost od 1. 1. 2020, některá ustanovení od 1. 1. 2021") require care.
- **Example:** synthetic.

### S3. Effective date before publication date
- **Definition:** datum účinnosti < datum vyhlášení in Sbírka zákonů (a true retroactive effect, which is exceptional).
- **Detect:** metadata comparison.
- **False positives:** medium-low; retroactivity is sometimes intended (e.g. tax acts), and "vyhlášení" may be recorded at a different granularity. Flag as high-severity candidate, not automatic error.
- **Example:** class known from tax amendments; no verified instance cited.

### S4. Two amendments of the same provision on the same date
- **Definition:** two 007 instructions touch the same F with the same effective date and conflicting types (UPDATUJE + ZRUSCAST, two VKLADA).
- **Detect:** group by (target, date); flag conflicts.
- **False versions:** medium; one may be editorial (OPRAVRED) or complementary (different sub-units). Compare at the deepest common level.
- **Example:** "sběrné novely" (consolidating many laws) frequently collide with sector amendments; no verified instance cited.

### S5. Double repeal / repeal of a repealed provision
- **Definition:** ZRUSCAST on a provision already repealed.
- **Detect:** chronological replay.
- **False positives:** low-medium; repealing an already-repealed provision is harmless but is a signal of defective consolidation (or of a "zrušení zrušení" revitalization).

### S6. Insertion collision
- **Definition:** VKLADA inserts "§ 5a" but "§ 5a" already exists.
- **Detect:** replay insertion on the version tree; flag duplicate labels (see T6).
- **False positives:** low.
- **Example:** the "§ 5a" mechanism is the standard Czech insertion tool; collisions occur when two novelas insert the same letter.

### S7. Renumbering without cross-reference update
- **Definition:** PRECISLUJE changes labels but 008 references still use old labels (see R5).
- **Detect:** as R5.

### S8. OPRAVRED (editorial correction) semantics
- **Definition:** an OPRAVRED link changes text without a legal amendment; may be an official erratum or a silent substantive change.
- **Detect:** diff OPRAVRED targets; classify changes (typo vs meaning). Flag OPRAVRED changing numerals, dates, cross-references, or "se" vs "se" (meaning) as high risk.
- **False positives:** medium; a correction of a typo is exactly what OPRAVRED is for. Severity = whether meaning changed.
- **Example:** errata (sdělení o opravě chyby) are the official variant; see G2.

### S9. Transitional provision never referenced
- **Definition:** a přechodné ustanovení refers to § N of the old wording, but no § N exists in the old act.
- **Detect:** resolve references in transitional sections against the old version at the act's effective date.
- **False positives:** medium; transitional sections intentionally cite repealed acts and old numbering (P5).

### S10. Sunset not matched by repeal
- **Definition:** see T5, using 007.

### S11. Instruction type semantically inconsistent
- **Definition:** ZRUSCAST on an already absent provision; UPDATUJE on a repealed provision; VKLADA of an existing provision; ZAMENUJE without a target; ZRUSPRED (repeal of a whole act) mixed with a provision-level instruction.
- **Detect:** replay each link against its target version.
- **False positives:** medium; the manual's exact semantics of each type must be verified first (I describe the common meaning: UPDATUJE = replace text, ZRUSCAST = repeal part, VKLADA = insert, ZRUSPRED = repeal, OPRAVRED = editorial correction, ZAMENUJE = substitution, PRECISLUJE = renumbering).

### S12. Text changed but no link
- **Definition:** diff between consecutive versions of an act shows a change not explained by any 007 link.
- **Detect:** diff version N vs N+1; match changed spans to link targets; report orphans.
- **False positives:** medium-high due to IRI instability and re-publication (see P10). Require exact text diff, not IRI diff.

### S13. Duplicated or contradictory links
- **Definition:** identical 007 link twice, or two links of different types for the same target/date.
- **Detect:** group and compare.

### S14. Off-by-one effective dates
- **Definition:** "1. 1." vs "31. 12." conventions; an amendment intended for a date but recorded a day earlier/later.
- **Detect:** compare the link's effective date with the date stated in the amendment's own text ("tento zákon nabývá účinnosti dnem ...").
- **False positives:** low; strong signal when the text states its own date.
- **Example:** classic: a link effective 31. 12. 2019 while the act says 1. 1. 2020.

### S15. Gaps or overlaps in fragment validity periods
- **Definition:** consecutive wording fragments have a gap (no text for a day) or overlap (two texts for the same day).
- **Detect:** build (od, do) intervals per fragment path; check continuity.
- **False positives:** medium; open-ended intervals and same-day transitions are normal. Overlaps are stronger signals than gaps.

### S16. Act-level temporal impossibility
- **Definition:** act has účinnost but no vyhlášení, or vice versa; effective date in the far future with no scheduled amendment; act "zrušen" before it ever became effective.
- **Detect:** metadata checks.

---

## 4. Czech-specific pitfalls (P) - do NOT flag these

### P1. "§ 5a" is legitimate
Inserted paragraphs use "§ 5a", "§ 5b", ... and can be later renumbered. "§ 5a" is not "§ 5 + a". Parse it as one token.

### P2. "odst. 2 písm. b)" nesting is legitimate
The hierarchy is ČÁST > HLAVA > Díl > ODDÍL > § > odstavec > písmeno > bod > věta. "Písm." can be a letter OR a number depending on the act; "bod" is usually a number. Don't assume one convention.

### P3. "ve znění pozdějších předpisů"
A standard formula (see R8). Its presence is not an error; it is a deliberate "dynamic" reference.

### P4. "v platném znění" / "v účinném znění"
Like P3. Only flag if the referenced act no longer exists.

### P5. Deliberate references to old acts
Přechodná, zrušovací and derogation provisions cite repealed acts on purpose; so do acts that apply to past periods (tax years, restitutions). Never flag without checking the section type and the as-of date.

### P6. Short titles
"zákon o daních z příjmů", "občanský zákoník", "správní řád" are standard. Only flag if the title is ambiguous between two acts or contradicts the číslo in the same sentence.

### P7. Implicit repeal
Czech law often repeals by "derogace" (a later act), explicit "zrušuje se", or ÚS annulment. A provision can be dead without any explicit ZRUSCAST. Conversely, "lex posterior" conflicts are not automatically errors - they are the ordinary way law changes. Treat implicit repeal only as a candidate.

### P8. Delayed ÚS derogation
A nález can postpone the effect of annulment ("odložení vykonatelnosti"). The provision remains valid and applicable until the postponed date. Do not flag references to it as broken before that date. See e.g. the ÚS's general stance in Pl. ÚS-st. 57/22 on postponement.

### P9. "zrušeno" ≠ "neplatné" for all purposes
Annulment removes the provision from the legal order prospectively, but it may still govern past relations. Also, ÚS can annul only individual words; the rest stays.

### P10. Fragment IRIs are unstable
e-Sbírka has announced that identifiers of fragments may change until 15. 1. 2027 (e-Legislativa rollout). Never pin errors to IRIs alone; key on (act, provision number, date). Re-run after each data refresh.

### P11. Multiple versions / "as announced" vs "consolidated"
The official text is the Sbírka zákonů announcement; the consolidated wording is informative. A discrepancy may be an e-Sbírka consolidation artifact, not a legal error. Label the source of each finding.

### P12. "dokument" vs "norma" level
References may target the act document, a part ("cast_1"), or a provision. Compare at the deepest resolvable level; absence at one level doesn't mean absence at another.

### P13. Citation conventions
"č.", "Sb.", "s.", "odst.", "písm.", "bod" with or without spaces, "ČR", "ÚS", "NSS" - stylistic variation is not an error.

### P14. Legislative abbreviations
"dále jen „X“" should be introduced at first use, but many acts define several abbreviations in one "definitions" section used later. Only flag use-before-definition for abbreviations, not for ordinary terms (see T7).

### P15. "platnost" vs "účinnost"
Both words are used correctly in different contexts; see T20 before flagging.

### P16. References inside historical wording
If you evaluate a fragment at a historical date D, "repealed" targets are correct there. Always evaluate per date, never against "today" only.

### P17. "písm. a) a b)" mentions only some items
Listing "písm. a) a b)" while c) exists is not an error - it may be a deliberate subset.

### P18. "se se" can be correct
E.g. "... se seznamem ..." - the two "se" are different words. Czech has homographs; only flag exact repeated tokens when they cannot both be grammatical.

### P19. "§ 5 odst. 2 věta druhá"
Sentence-level references often cannot be resolved to a fragment; don't flag as nonexistent.

### P20. Same number, different act
Czech citation requires the year: "č. 45/2013 Sb." vs "č. 45/2016 Sb.". Don't match acts by číslo alone.

### P21. Municipal law is not in e-Sbírka
Municipal regulations are published in the Sbírka právních předpisů územních samosprávných celků; don't expect them in the Sbírka zákonů dataset.

---

## 5. Ground truth and useful open data (G)

### G1. Ústavní soud (Constitutional Court)
- **NALUS** (nalus.usoud.cz): full-text decisions (nálezy and usnesení), search by sp. zn.
- **usoud.cz**: "Publikované nálezy" PDFs and press summaries; the official website.
- **Sbírka nálezů a usnesení ÚS** (print series) and the **Sbírka zákonů "Sdělení Ústavního soudu"**: when a nález annuls a provision, the court's announcement is published in the Sbírka zákonů as a legal act (e.g. Sdělení č. 4/2023 Sb., 57/2023 Sb.). This is the best bridge to e-Sbírka: the sdělení states the nález number and what was annulled.
- What to use as ground truth: the **operative part (výrok)** of the nález, not the reasoning; parse "zrušuje se ... dnem ...", "slova ...", "odkládá vykonatelnost".
- Caveat: I am not aware of an official machine-readable open-data API from ÚS; check data.gov.cz and the NALUS export options before relying on scraping. Stanoviska pléna (Pl. ÚS-st.) are opinions, not binding decisions, but are useful context.

### G2. Sbírka zákonů errata - "sdělení o opravě chyby"
Under § 14 zákona č. 222/2016 Sb., o Sbírce zákonů a mezinárodních smluv, the publisher issues an official errata notice. These are **gold labels for typos** (they name the act and often the words corrected) and are themselves in e-Sbírka as acts. Mine them to calibrate T14/T17/S8.

### G3. Důvodové zprávy and sněmovní tisky (psp.cz)
The explanatory report and the bill text show the intended wording, useful to distinguish "intended change" from "error".

### G4. e-Legislativa
The new drafting system (once in production) is the future official source of structured texts and should reduce consolidation artifacts.

### G5. Court decisions beyond ÚS
- **NSS** (nssoud.cz) and **NS** (nsoud.cz): decisions interpreting broken references, often stating "the reference should read ...".
- Justice.cz datasets (if available) for court practice.

### G6. data.gov.cz (NKOD) and other Czech open data
- e-Sbírka datasets (acts, fragments, binary files, digital copies, consolidated versions) under provider 00007064.
- ARES (companies), Registr smluv, ISIR (insolvency), RÚIAN, ČSÚ, ČNB, open data of ministries - useful for context (e.g. who is the addressee of a duty), not for the legal text itself.
- Sbírka právních předpisů územních samosprávných celků for municipal law (check whether an open dataset exists).

### G7. EUR-Lex
For EU-law references (R14): regulation/directive identifiers, repeal and replacement status.

### G8. Commercial consolidations as cross-check (not open)
ASPI, Codexis, Beck, Zákony pro lidi - useful to confirm a discrepancy, but licensing restricts redistribution. Never treat them as ground truth without checking the announced text.

### G9. e-Sbírka API
The official REST API and the open-data dumps include change feeds (new, repealed, changed, **depublished** wording). Keep the version history: a finding can disappear after depublication.

### G10. Civil-society trackers
e.g. chybavzakone.cz, which tracks errors in Czech acts - useful as an informal corpus of known problems (verify each against the official text).

### G11. Normative rules for drafting
- Zákon č. 222/2016 Sb. (Sbírka zákonů, publication and errata).
- Legislativní pravidla vlády (government drafting rules) - the normative checklist for numbering, references, definitions, abbreviations.
- Metodické materiály Ministerstva vnitra / e-Legislativa.

### G12. Ústava and ÚS Act
- Art. 89 odst. 1 Ústavy: ÚS decisions are enforceable on publication unless postponed.
- Zákon č. 182/1993 Sb., o Ústavním soudu: publication of nálezy in the Sbírka zákonů.

---

## 6. Suggested triage

Priority = severity × confidence × frequency, with these defaults:

| Family | Severity | Confidence | Notes |
|---|---|---|---|
| R1/R6 repealed target | high | medium | needs date + section-type filter |
| R2 nonexistent target | high | medium | parsing is the main risk |
| R3 ÚS annulled | high | medium | use výrok + postponed dates |
| R4/R11/R12 sub-unit/range | medium | medium | parse levels carefully |
| R18 text vs IRI | medium | high | strongest automated signal |
| R9 future break | medium | medium | scheduled repeals |
| T1 duplicate words | low | high | whitelist Czech homographs |
| T2 impossible dates | high | very high | cheap win |
| T4 expired term | medium | medium | exclude transitional text |
| T6 numbering | high | medium | duplicates only, not gaps |
| T7 use-before-definition | medium | medium | abbreviations only |
| S1-S6 amendment replay | high | medium | needs exact 007 semantics |
| S8 OPRAVRED | high | medium | only meaning-changing corrections |
| T10/T15/T18 semantic | low | low | LLM review queue |

Practical order: start with T2 (cheap, exact), R18 (strong), S11/S1 (structural replay), R3 (needs ÚS ground truth), then R1/R6 with date logic, then semantic review.

## 7. Normalization notes

- Split citations into a path: act (číslo/rok), §, odst., písm., bod, věta; keep the raw string.
- Czech tokens: "§" can be followed by "5a", "5 a 6", "5 až 7", "5 odst. 2"; "odst." can be "odst.", "odstavec", "odst.", "odst"; "písm." can be "písm.", "písm", "písmeno"; "č." and "Sb."; "s." for pages in citations of the Sbírka nálezů.
- Roman numerals are used for ČÁST/ČLÁNEK in novelas ("čl. IV") - parse them, don't confuse with "odst. 4".
- Dates: Czech format d. m. yyyy; watch "1. 1. 2020" vs "1.1.2020" vs "1. ledna 2020".
- Normalize dashes (-, –, —) and non-breaking spaces before diffing.
- Keep an "as-of" date with every finding; never report a finding without it.
- For each finding, store: check id, act, provision path, as-of date, source (text/link/ÚS), evidence snippet, severity, confidence, and whether it is in the \`odkaz-vyžaduje-revizi\` set (prior, not verdict).

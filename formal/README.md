# `formal` – the Python formalization layer for lawcheck-cz

Turns the e-Sbírka open-data dumps into a **typed temporal graph** of Czech law
and runs small, pure-Python **checkers** over it to find suspicious references
and amendment conflicts. No Lean, no external dependencies (standard library
only, Python 3.12+).

```
formal/
  model.py       dataclasses + IRI/date helpers
  graph.py       streaming loaders and the temporal Graph
  rules.py       the rule DSL and the example rules
  cli.py         python -X utf8 -m formal.cli check ...
  test_formal.py unit tests on synthetic fixtures
```

## What it does

`graph.build_graph(data_dir)` streams the dumps and builds a `Graph`:

| input | what is loaded |
|---|---|
| `006.json.gz` | act lifetimes: effective-from, effective-to / cancellation |
| `002PravniAkt.json.gz` | act citations, titles and wording versions (optional, `--no-acts` to skip) |
| `007.json.gz` | amendment links: novela → target fragment, instruction type, effective date |
| `008.json.gz` | cross-references: source fragment → target fragments |
| `003.json.gz` | wording fragments, only with `--existence` (1.2 GB, slow) |

Everything is streamed: the envelope files are pretty-printed, so items are
decoded one by one with `json.JSONDecoder.raw_decode` on a bounded buffer –
`json.load` is never used on `008.json.gz` or `003.json.gz`.

The graph knows, for every fragment IRI (`.../ACT/DATE/dokument/PATH/frag_N`):

* the act and wording version it belongs to (`model.split_fragment_iri`),
* which provisions it references and which references point at it,
* which amendments inserted, changed or deleted it and when
  (`VKLADA` = insert, `ZRUSCAST`/`ZRUSPRED` = delete, the rest = modify),
* whether an act has ended (`Graph.act_ended_at`).

## The rule DSL

A rule is just a function `Graph -> Iterator[Finding]`, registered by name:

```python
from formal.rules import Finding, rule
from formal.graph import Graph

@rule("my-rule", "One line description", severity="warning")
def my_rule(graph: Graph):
    for ref in graph.references:
        if ...:
            yield Finding(rule="my-rule", subject=ref.src,
                          targets=ref.targets, message="...")
```

`Finding` carries `rule`, `subject`, `targets`, `severity`, `date`, `message`
and free-form `details`; `Finding.to_dict()` gives JSON-ready output. The
severity of a finding defaults to the severity of its rule.

Built-in rules:

| rule | meaning |
|---|---|
| `reference-to-repealed-target` | a reference points at a provision deleted by an amendment no later than the source wording |
| `reference-to-never-existent-target` | a reference points at a provision that is neither an existing fragment (003), nor created by an amendment, nor a source of any reference |
| `self-reference` | a provision references itself (same fragment, or same act + citation path at another date) |
| `reference-to-ended-act` | a reference points into an act that ended before the referencing wording took effect |
| `contradiction-candidate` | placeholder for contradiction detection: a fragment is deleted and re-inserted with the same effective date |

Run all of them, or a subset by name:

```powershell
python -X utf8 -m formal.cli check --data . --rules all --out out\formal_findings.jsonl
python -X utf8 -m formal.cli check --data . --rules self-reference,reference-to-ended-act
```

Useful options: `--limit N` (first N references), `--amendment-limit N`
(first N amendment links), `--no-acts` (skip 002), `--existence` (stream 003 to
verify targets really exist), `--progress` (heartbeats on stderr),
`--max-findings N`.

The exit code is `0` on success, `1` when a finding of severity `error` was
emitted, `2` on bad input.

## Adding a rule

1. Write the function in `rules.py` (or your own module) and decorate it with
   `@rule(name, description, severity=...)`.
2. Use the graph accessors (`references`, `references_from`, `references_to`,
   `amendments_to`, `removed_at`, `created_at`, `version_date`,
   `act_ended_at`, `is_existing`, ...) instead of touching raw items.
3. Add a test with a tiny fixture in `test_formal.py` – `build_fixture` writes a
   complete fake dataset (002/003/006/007/008) into a temp directory.
4. Run `python -X utf8 -m unittest formal.test_formal`.

Rules are independent: each rule re-scans the graph, so a single finding is
never duplicated across rules, and adding a rule cannot break another one.

## Limitations

* This is the **Python formalization layer**, not a proof system. Rules are
  executable checks; "contradiction detection" is only a structural placeholder
  until normative text is compared (needs 003 text and a semantic check).
* Without `--existence` the graph only knows fragments mentioned in 007/008, so
  `reference-to-never-existent-target` is a heuristic and says so in the
  finding details (`verified_against_003`).
* `odkaz-vyžaduje-revizi` is *not* treated as an error: it only means e-Sbírka
  itself is unsure about the resolution.
* Act lifetimes come from 006 metadata; an act without an end date is treated
  as still valid.
* An optional **Lean export** (emitting the graph and rules as Lean data or
  theorems for machine-checked proofs) could be added later; nothing in this
  package depends on it.
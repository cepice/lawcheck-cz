"""Unit tests for the formalization layer on tiny synthetic fixtures.

Run with::

    python -X utf8 -m unittest formal.test_formal
"""

from __future__ import annotations

import gzip
import io
import json
import tempfile
import unittest
from pathlib import Path

from .graph import Graph, build_graph, iter_items
from .model import (
    normalize_date,
    provision_path_key,
    split_fragment_iri,
)
from .rules import Finding, run_rules

ACT_A = "esel-esb:eli/cz/sb/2000/1"
ACT_B = "esel-esb:eli/cz/sb/2000/2"


def frag(act: str, date: str, path: str, frag_id: int = 1) -> str:
    """Build a fragment IRI for the fixtures."""
    return f"{act}/{date}/dokument/norma/{path}/frag_{frag_id}"


def write_envelope(path: Path, items: list[dict[str, object]]) -> None:
    """Write an e-Sbírka style gzip envelope file."""
    payload = json.dumps({"položky": items}, ensure_ascii=False, indent=1)
    with gzip.open(path, "wt", encoding="utf-8") as handle:
        handle.write(payload)


def reference_item(
    odkaz_id: int,
    src: str,
    targets: list[str],
    citation: str = "§ 1",
    kind: str = "INTUSTAN",
) -> dict[str, object]:
    """Build one 008 cross-reference item."""
    return {
        "typ": "právní-akt-odkaz",
        "iri": f"esel-esb:právní-akt-odkaz/{odkaz_id}",
        "odkaz-id": odkaz_id,
        "odkaz-base-id": odkaz_id,
        "odkaz-base-iri": f"esel-esb:právní-akt-odkaz/{odkaz_id}",
        "odkaz-citace-cíl": citation,
        "odkaz-je-externí": False,
        "odkaz-je-statický": False,
        "odkaz-vyžaduje-revizi": False,
        "cis-esb-typ-vazba-odkazu": {"iri": f"esel-esb:cis-esb-typ-vazba-odkazu/položka/{kind}"},
        "cis-esb-typ-vazba-odkazu-položka": kind,
        "cis-esb-typ-externí-odkaz": None,
        "cis-esb-typ-externí-odkaz-položka": None,
        "znění-cíl-dokument-id": 1,
        "znění-fragment-cíl": [
            {"iri": target, "znění-dokument-id": 1, "kotva": "par_1"} for target in targets
        ],
        "znění-fragment-zdroj": {"iri": src, "znění-dokument-id": 1},
        "odkaz-adresa-url": None,
    }


def amendment_item(
    vazba_id: int,
    novela: str,
    target: str,
    instruction: str,
    effective: str,
    source: str | None = None,
) -> dict[str, object]:
    """Build one 007 amendment link item."""
    return {
        "typ": "právní-akt-vazba-konsolidační",
        "iri": f"esel-esb:právní-akt-vazba-konsolidační/{vazba_id}",
        "vazba-konsolidační-id": vazba_id,
        "vazba-konsolidační-účinnost-od": effective,
        "cis-esb-typ-novelizační-instrukce": {
            "iri": f"esel-esb:cis-esb-typ-novelizační-instrukce/položka/{instruction}"
        },
        "cis-esb-typ-novelizační-instrukce-položka": instruction,
        "znění-fragment-novela": {"iri": novela, "znění-dokument-id": 1},
        "znění-fragment-zdroj": {"iri": source, "znění-dokument-id": 1} if source else None,
        "znění-fragment-cíl": {"iri": target, "znění-dokument-id": 1},
        "vazba-konsolidační-konflikt": None,
        "vazba-konsolidační-účinnost-textem": None,
    }


def metadata_item(act: str, citation: str, effective_from: str | None, ended: str | None) -> dict[str, object]:
    """Build one 006 act metadata item."""
    return {
        "typ": "právní-akt-metadata",
        "iri": f"esel-esb:právní-akt-metadata/{citation}",
        "akt-iri": act,
        "akt-citace": citation,
        "akt-název-vyhlášený": f"Act {citation}",
        "metadata-datum-účinnosti-od": effective_from,
        "metadata-datum-účinnosti-do": ended,
        "metadata-datum-zrušení": None,
    }


def build_fixture(root: Path, with_metadata: bool = True) -> Path:
    """Write a tiny but complete fake dataset into ``root`` and return it."""
    old = frag(ACT_A, "2001-01-01", "par_5", 10)       # deleted target
    old_version = frag(ACT_B, "2001-01-01", "par_1", 20)  # source wording
    newer = frag(ACT_B, "2005-01-01", "par_1", 21)        # source wording after deletion
    inserted = frag(ACT_A, "2010-01-01", "par_9", 30)     # created by amendment
    self_ref = frag(ACT_B, "2001-01-01", "par_2", 22)
    ended_target = frag(ACT_A, "2001-01-01", "par_6", 11)  # act A ended in 2002
    ghost = frag(ACT_A, "2001-01-01", "par_404", 99)       # never exists
    novela = frag(ACT_B, "2002-01-01", "novela/par_1", 40)
    conflicting = frag(ACT_A, "2003-01-01", "par_7", 12)

    references = [
        reference_item(1, old_version, [old]),                # repealed before source
        reference_item(2, newer, [old]),                      # deleted before 2005
        reference_item(3, old_version, [ghost]),               # never exists
        reference_item(4, self_ref, [self_ref]),               # self reference
        reference_item(5, newer, [ended_target]),              # act ended 2002 < 2005
        reference_item(6, inserted, [inserted]),               # created later, still self ref
    ]
    amendments = [
        amendment_item(1, novela, old, "ZRUSCAST", "2002-06-01", source=old),
        amendment_item(2, novela, inserted, "VKLADA", "2003-01-01"),
        amendment_item(3, novela, conflicting, "ZRUSCAST", "2004-01-01", source=conflicting),
        amendment_item(4, novela, conflicting, "VKLADA", "2004-01-01"),
    ]
    metadata = [
        metadata_item(ACT_A, "1/2000 Sb.", "2000-01-01", "2002-12-31"),
        metadata_item(ACT_B, "2/2000 Sb.", "2000-01-01", None),
    ]
    write_envelope(root / "008.json.gz", references)
    write_envelope(root / "007.json.gz", amendments)
    if with_metadata:
        write_envelope(root / "006.json.gz", metadata)
    write_envelope(root / "002PravniAkt.json.gz", [])
    write_envelope(root / "003.json.gz", [{"iri": inserted}, {"iri": old}])
    return root


class ModelTests(unittest.TestCase):
    """IRI and date helpers."""

    def test_normalize_date_sentinels(self) -> None:
        self.assertEqual(normalize_date("2001-01-01"), "2001-01-01")
        self.assertIsNone(normalize_date("0000-00-00"))
        self.assertIsNone(normalize_date("3000-01-27"))
        self.assertIsNone(normalize_date(None))
        self.assertIsNone(normalize_date(""))

    def test_split_fragment_iri(self) -> None:
        loc = split_fragment_iri(frag(ACT_A, "2001-01-01", "par_5", 10))
        self.assertEqual(loc.act, ACT_A)
        self.assertEqual(loc.version, f"{ACT_A}/2001-01-01")
        self.assertEqual(loc.path, "norma/par_5/frag_10")
        self.assertEqual(loc.date, "2001-01-01")

    def test_split_non_fragment_iri(self) -> None:
        loc = split_fragment_iri("esel-esb:právní-akt-odkaz/42")
        self.assertIsNone(loc.act)
        self.assertIsNone(loc.path)

    def test_as_published_version(self) -> None:
        loc = split_fragment_iri(frag(ACT_A, "0000-00-00", "par_1", 1))
        self.assertEqual(loc.act, ACT_A)
        self.assertIsNone(loc.date)

    def test_provision_path_key(self) -> None:
        self.assertEqual(provision_path_key("norma/par_5/frag_10"), "norma/par_5")
        self.assertEqual(provision_path_key("norma/par_5"), "norma/par_5")
        self.assertIsNone(provision_path_key(None))


class StreamingTests(unittest.TestCase):
    """The envelope streamer."""

    def test_iter_items_gzip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.json.gz"
            items = [{"a": 1}, {"b": "čšž"}, {"c": [1, 2, 3]}]
            write_envelope(path, items)
            self.assertEqual(list(iter_items(path)), items)

    def test_iter_items_plain_pretty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.json"
            items = [{"a": 1}, {"b": 2}]
            path.write_text(json.dumps({"položky": items}, indent=2, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(list(iter_items(path)), items)

    def test_truncated_array(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "incomplete.json"
            path.write_text('{"položky":[{}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unterminated"):
                list(iter_items(path))

    def test_limit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.json"
            path.write_text(json.dumps({"položky": [{"i": i} for i in range(10)]}), encoding="utf-8")
            self.assertEqual(len(list(iter_items(path))), 10)


class GraphTests(unittest.TestCase):
    """Building the temporal graph from fixtures."""

    def test_build_graph_stats(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data = build_fixture(Path(tmp))
            graph = build_graph(data)
            stats = graph.stats()
            self.assertEqual(stats["references"], 6)
            self.assertEqual(stats["amendments"], 4)
            self.assertEqual(stats["removed"], 2)
            self.assertEqual(stats["created"], 2)
            self.assertIn(ACT_A, graph.acts)
            self.assertEqual(graph.acts[ACT_A].ended_at, "2002-12-31")

    def test_limit_option(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data = build_fixture(Path(tmp))
            graph = build_graph(data, limit=2)
            self.assertEqual(len(graph.references), 2)
            self.assertEqual(len(graph.amendments), 4)  # amendments are separate now
            graph = build_graph(data, limit=2, amendment_limit=1)
            self.assertEqual(len(graph.amendments), 1)

    def test_existence_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data = build_fixture(Path(tmp))
            graph = build_graph(data)
            self.assertFalse(graph.existence_loaded)
            from .graph import collect_existing

            collect_existing(data, graph)
            self.assertTrue(graph.existence_loaded)
            self.assertTrue(graph.is_existing(frag(ACT_A, "2010-01-01", "par_9", 30)))


class RuleTests(unittest.TestCase):
    """The checker DSL and the example rules."""

    def run_rule(self, tmp: str, name: str) -> list[Finding]:
        graph = build_graph(build_fixture(Path(tmp)))
        return list(run_rules(graph, [name]))

    def test_reference_to_repealed_target(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            findings = self.run_rule(tmp, "reference-to-repealed-target")
            # the 2001 source wording is before the 2002 deletion, so only the
            # 2005 wording references a target that was already gone
            self.assertEqual(len(findings), 1)
            self.assertEqual(findings[0].date, "2002-06-01")
            self.assertTrue(all(f.rule == "reference-to-repealed-target" for f in findings))

    def test_reference_to_never_existent_target(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            findings = self.run_rule(tmp, "reference-to-never-existent-target")
            targets = [t for f in findings for t in f.targets]
            self.assertIn(frag(ACT_A, "2001-01-01", "par_404", 99), targets)

    def test_self_reference(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            findings = self.run_rule(tmp, "self-reference")
            subjects = {f.subject for f in findings}
            self.assertIn(frag(ACT_B, "2001-01-01", "par_2", 22), subjects)
            self.assertIn(frag(ACT_A, "2010-01-01", "par_9", 30), subjects)

    def test_reference_to_ended_act(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            findings = self.run_rule(tmp, "reference-to-ended-act")
            # three 2005 sources point into act A, which ended 2002-12-31
            self.assertEqual(len(findings), 3)
            self.assertTrue(all(f.date == "2002-12-31" for f in findings))

    def test_contradiction_candidate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            findings = self.run_rule(tmp, "contradiction-candidate")
            self.assertEqual(len(findings), 1)
            self.assertEqual(findings[0].targets, (frag(ACT_A, "2003-01-01", "par_7", 12),))

    def test_all_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            graph = build_graph(build_fixture(Path(tmp)))
            findings = list(run_rules(graph, ["all"]))
            self.assertGreaterEqual(len(findings), 6)

    def test_unknown_rule(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            graph = build_graph(build_fixture(Path(tmp)))
            with self.assertRaises(KeyError):
                list(run_rules(graph, ["does-not-exist"]))

    def test_finding_serialization(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            graph = build_graph(build_fixture(Path(tmp)))
            finding = next(iter(run_rules(graph, ["self-reference"])))
            payload = finding.to_dict()
            self.assertEqual(payload["rule"], "self-reference")
            json.dumps(payload)


class CliTests(unittest.TestCase):
    """The command line interface."""

    def test_check_writes_jsonl(self) -> None:
        from .cli import main

        with tempfile.TemporaryDirectory() as tmp:
            data = build_fixture(Path(tmp))
            out = Path(tmp) / "findings.jsonl"
            code = main(["check", "--data", str(data), "--rules", "all", "--out", str(out)])
            self.assertEqual(code, 1)  # reference-to-ended-act is an error
            lines = out.read_text(encoding="utf-8").splitlines()
            self.assertGreaterEqual(len(lines), 6)
            self.assertTrue(all(json.loads(line)["rule"] for line in lines))

    def test_check_missing_data(self) -> None:
        from .cli import main

        with tempfile.TemporaryDirectory() as tmp:
            code = main(["check", "--data", tmp, "--rules", "all"])
            self.assertEqual(code, 2)

    def test_check_unknown_rule(self) -> None:
        from .cli import main

        with tempfile.TemporaryDirectory() as tmp:
            data = build_fixture(Path(tmp))
            code = main(["check", "--data", str(data), "--rules", "nope"])
            self.assertEqual(code, 2)

    def test_check_limit(self) -> None:
        from .cli import main

        with tempfile.TemporaryDirectory() as tmp:
            data = build_fixture(Path(tmp))
            out = Path(tmp) / "findings.jsonl"
            main(["check", "--data", str(data), "--limit", "4", "--out", str(out)])
            lines = out.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 5)  # the full graph has 9 findings


if __name__ == "__main__":
    unittest.main()
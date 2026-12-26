"""Temporal graph over Czech-law versions, provisions, references and amendments.

The graph is built by streaming the e-Sbírka dumps (the envelope files are
pretty-printed, so items are decoded incrementally with
``json.JSONDecoder.raw_decode`` instead of ever loading a whole file).

Nodes are fragment IRIs (provisions).  For every provision the graph knows
which act and wording version it belongs to, and the edges are:

* references (008): source provision -> target provisions;
* amendment links (007): amendment fragment -> changed target fragment, with
  the instruction type and the date it became effective.

Act lifetimes come from 006 (effective/ending dates) and act citations from
002/006.
"""

from __future__ import annotations

import gzip
import json
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, TextIO

from .model import (
    Act,
    AmendmentLink,
    FragmentLoc,
    Provision,
    Reference,
    Version,
    normalize_date,
    provision_path_key,
    split_fragment_iri,
)

DATA_FILES = {
    "acts": "002PravniAkt.json.gz",
    "fragments": "003.json.gz",
    "metadata": "006.json.gz",
    "amendments": "007.json.gz",
    "references": "008.json.gz",
}


class Progress:
    """Minimal progress reporter: a heartbeat every ``every`` items."""

    def __init__(self, label: str, every: int = 100_000, stream: TextIO | None = None) -> None:
        self.label = label
        self.every = every
        self.stream = stream
        self.count = 0

    def tick(self, n: int = 1) -> None:
        """Count items and print a heartbeat when the interval is reached."""
        self.count += n
        if self.stream and self.count % self.every < n:
            print(f"[{self.label}] {self.count:,} items", file=self.stream, flush=True)

    def done(self) -> None:
        """Report the final count."""
        if self.stream:
            print(f"[{self.label}] done: {self.count:,} items", file=self.stream, flush=True)


def iter_items(path: Path) -> Iterator[dict[str, Any]]:
    """Yield the items of an e-Sbírka envelope file ``{"položky": [...]}``.

    Works on gzip or plain UTF-8 JSON and never holds more than one item plus
    a bounded text buffer in memory: items are decoded with
    ``json.JSONDecoder.raw_decode`` from a growing buffer, and the buffer is
    only compacted once per read chunk (never per item), so streaming stays
    linear even for the 329 MB ``008`` dump.

    Args:
        path: Envelope file, gzip-compressed or plain.

    Yields:
        Each decoded item, in file order.

    Raises:
        ValueError: if the file does not contain a ``položky`` array.
    """
    opener = gzip.open if str(path).endswith(".gz") else open
    decoder = json.JSONDecoder()
    with opener(path, "rt", encoding="utf-8") as handle:
        buffer = ""
        pos = 0
        started = False
        chunk = 8 << 20
        while True:
            data = handle.read(chunk)
            if data:
                buffer = buffer[pos:] + data
                pos = 0
                chunk = min(chunk * 2, 64 << 20)
            if not started:
                index = buffer.find("[", pos)
                if index < 0:
                    if not data:
                        raise ValueError(f"no items array in {path}")
                    pos = len(buffer)
                    continue
                pos = index + 1
                started = True
            while True:
                while pos < len(buffer) and buffer[pos] in " \t\r\n,":
                    pos += 1
                if pos >= len(buffer):
                    break
                if buffer[pos] == "]":
                    return
                try:
                    item, end = decoder.raw_decode(buffer, pos)
                except json.JSONDecodeError:
                    if not data:
                        raise
                    break
                pos = end
                yield item
            if not data:
                raise ValueError(f"unterminated items array in {path}")


def _iri_of(value: Any) -> str | None:
    """Extract the ``iri`` of a ``{iri: ...}`` wrapper, tolerating None."""
    if isinstance(value, dict):
        iri = value.get("iri")
        return iri if isinstance(iri, str) else None
    return None


def load_acts(path: Path, progress: Progress | None = None) -> dict[str, Act]:
    """Load acts and their wording versions from 002 (or 006 metadata).

    Every wording version IRI is registered as a key mapping to the act.
    """
    acts: dict[str, Act] = {}
    for item in iter_items(path):
        iri = item.get("iri") or item.get("akt-iri")
        if not isinstance(iri, str):
            continue
        citation = item.get("akt-citace") or item.get("metadata-citace") or ""
        title = item.get("akt-název-vyhlášený") or item.get("metadata-název") or ""
        acts[iri] = Act(eli=iri, citation=citation, title=title)
        for version in item.get("právní-akt-znění") or ():
            version_iri = _iri_of(version)
            if version_iri:
                acts.setdefault(version_iri, acts[iri])
        if progress:
            progress.tick()
    if progress:
        progress.done()
    return acts


def load_act_metadata(path: Path, progress: Progress | None = None) -> dict[str, Act]:
    """Load act lifetimes (effective from / ended at) from 006 metadata."""
    acts: dict[str, Act] = {}
    for item in iter_items(path):
        iri = item.get("akt-iri")
        if not isinstance(iri, str):
            continue
        ended = (
            normalize_date(item.get("metadata-datum-účinnosti-do"))
            or normalize_date(item.get("metadata-datum-zrušení"))
        )
        acts[iri] = Act(
            eli=iri,
            citation=item.get("akt-citace") or "",
            title=item.get("akt-název-vyhlášený") or "",
            effective_from=normalize_date(item.get("metadata-datum-účinnosti-od")),
            ended_at=ended,
        )
        if progress:
            progress.tick()
    if progress:
        progress.done()
    return acts


def _reference_of(item: dict[str, Any]) -> Reference | None:
    src = _iri_of(item.get("znění-fragment-zdroj"))
    if not src:
        return None
    targets = tuple(
        iri for iri in (_iri_of(t) for t in item.get("znění-fragment-cíl") or ()) if iri
    )
    return Reference(
        src=src,
        citation_text=item.get("odkaz-citace-cíl") or "",
        kind=item.get("cis-esb-typ-vazba-odkazu-položka") or "NEZNAMY",
        targets=targets,
        odkaz_id=item.get("odkaz-id"),
        base=item.get("odkaz-base-iri"),
        external=bool(item.get("odkaz-je-externí")),
        requires_revision=bool(item.get("odkaz-vyžaduje-revizi")),
    )


def load_references(
    path: Path,
    progress: Progress | None = None,
    limit: int | None = None,
) -> Iterator[Reference]:
    """Stream cross-references from 008, optionally stopping after ``limit``."""
    emitted = 0
    for item in iter_items(path):
        reference = _reference_of(item)
        if progress:
            progress.tick()
        if reference is None:
            continue
        yield reference
        emitted += 1
        if limit is not None and emitted >= limit:
            break


def _amendment_of(item: dict[str, Any]) -> AmendmentLink | None:
    target = _iri_of(item.get("znění-fragment-cíl"))
    source = _iri_of(item.get("znění-fragment-zdroj"))
    novela = _iri_of(item.get("znění-fragment-novela"))
    if not (target or source or novela):
        return None
    return AmendmentLink(
        novela=novela,
        source=source,
        target=target,
        instruction=item.get("cis-esb-typ-novelizační-instrukce-položka") or "NEZNAMY",
        effective_from=normalize_date(item.get("vazba-konsolidační-účinnost-od")),
    )


def load_amendments(
    path: Path,
    progress: Progress | None = None,
    limit: int | None = None,
) -> Iterator[AmendmentLink]:
    """Stream amendment links from 007, optionally stopping after ``limit``."""
    emitted = 0
    for item in iter_items(path):
        link = _amendment_of(item)
        if progress:
            progress.tick()
        if link is None:
            continue
        yield link
        emitted += 1
        if limit is not None and emitted >= limit:
            break


@dataclass(slots=True)
class Graph:
    """Temporal in-memory graph of provisions, references and amendments."""

    acts: dict[str, Act] = field(default_factory=dict)
    _versions: dict[str, Version] = field(default_factory=dict)
    _provisions: dict[str, Provision] = field(default_factory=dict)
    _references: list[Reference] = field(default_factory=list)
    _amendments: list[AmendmentLink] = field(default_factory=list)
    _outgoing: dict[str, list[int]] = field(default_factory=lambda: defaultdict(list))
    _targeted: set[str] = field(default_factory=set)
    _amended: dict[str, list[int]] = field(default_factory=lambda: defaultdict(list))
    _created: dict[str, str | None] = field(default_factory=dict)
    _removed: dict[str, str | None] = field(default_factory=dict)
    _existing: set[str] = field(default_factory=set)
    existence_loaded: bool = False

    # -- construction -------------------------------------------------------

    def add_reference(self, reference: Reference) -> None:
        """Add a reference edge, registering its source and target provisions."""
        index = len(self._references)
        self._references.append(reference)
        self._outgoing[reference.src].append(index)
        self._ensure_provision(reference.src)
        for target in reference.targets:
            self._targeted.add(target)
            self._ensure_provision(target)

    def add_amendment(self, link: AmendmentLink) -> None:
        """Add an amendment instruction and register the fragments it touches."""
        index = len(self._amendments)
        self._amendments.append(link)
        if link.target:
            self._amended[link.target].append(index)
            self._ensure_provision(link.target)
        if link.novela:
            self._ensure_provision(link.novela)
        if link.source:
            self._ensure_provision(link.source)

    def _ensure_provision(self, iri: str) -> None:
        if iri in self._provisions:
            return
        loc = split_fragment_iri(iri)
        self._provisions[iri] = Provision(iri=iri, act=loc.act, path=loc.path)
        if loc.version:
            self._versions.setdefault(loc.version, Version(iri=loc.version, effective_from=loc.date))

    def finalize(self) -> None:
        """Derive provision lifetimes from the amendment instructions."""
        for link in self._amendments:
            if not link.target:
                continue
            if link.instruction == "VKLADA":
                self._created.setdefault(link.target, link.effective_from)
            elif link.instruction in ("ZRUSCAST", "ZRUSPRED"):
                self._removed[link.target] = link.effective_from

    # -- accessors ----------------------------------------------------------

    @property
    def references(self) -> list[Reference]:
        """All reference edges in insertion order."""
        return self._references

    @property
    def amendments(self) -> list[AmendmentLink]:
        """All amendment instructions in insertion order."""
        return self._amendments

    @property
    def provisions(self) -> dict[str, Provision]:
        """Provision IRI -> provision."""
        return self._provisions

    @property
    def versions(self) -> dict[str, Version]:
        """Wording version IRI -> version."""
        return self._versions

    def provision(self, iri: str) -> Provision | None:
        """Return the provision for ``iri`` if it was seen."""
        return self._provisions.get(iri)

    def act_of(self, iri: str) -> Act | None:
        """Return the act a provision belongs to."""
        provision = self._provisions.get(iri)
        if provision is None or provision.act is None:
            return None
        act = self.acts.get(provision.act)
        if act is not None:
            return act
        loc = split_fragment_iri(iri)
        return self.acts.get(loc.version or "") if loc.version else None

    def references_from(self, iri: str) -> list[Reference]:
        """References whose source is the provision ``iri``."""
        return [self._references[i] for i in self._outgoing.get(iri, ())]

    def references_to(self, iri: str) -> list[Reference]:
        """References with ``iri`` among their targets."""
        return [r for r in self._references if iri in r.targets]

    def amendments_to(self, iri: str) -> list[AmendmentLink]:
        """Amendment instructions that changed the fragment ``iri``."""
        return [self._amendments[i] for i in self._amended.get(iri, ())]

    def is_targeted(self, iri: str) -> bool:
        """Whether any reference points at ``iri``."""
        return iri in self._targeted

    def is_known(self, iri: str) -> bool:
        """Whether the provision was seen as a source or target anywhere."""
        return iri in self._provisions

    def is_existing(self, iri: str) -> bool:
        """Whether 003 lists the fragment as part of a consolidated wording."""
        return iri in self._existing

    def mark_existing(self, iri: str) -> None:
        """Register a fragment as existing (used by the optional 003 pass)."""
        self._existing.add(iri)
        self._ensure_provision(iri)

    def is_removed(self, iri: str) -> bool:
        """Whether an amendment deleted the fragment ``iri``."""
        return iri in self._removed

    def removed_at(self, iri: str) -> str | None:
        """Effective date of the deletion of ``iri``, if known."""
        return self._removed.get(iri)

    def created_at(self, iri: str) -> str | None:
        """Effective date of the insertion of ``iri``, if known."""
        return self._created.get(iri)

    def version_date(self, iri: str) -> str | None:
        """Effective date of the wording version a fragment belongs to."""
        loc = split_fragment_iri(iri)
        return loc.date

    def act_ended_at(self, act_iri: str | None) -> str | None:
        """End of validity of an act, if the metadata knows one."""
        if not act_iri:
            return None
        act = self.acts.get(act_iri)
        return act.ended_at if act else None

    def act_key(self, iri: str) -> str | None:
        """Act IRI of a fragment, with the wording date stripped."""
        return split_fragment_iri(iri).act

    def path_key(self, iri: str) -> str | None:
        """Citation path of a fragment without the technical frag suffix."""
        return provision_path_key(split_fragment_iri(iri).path)

    def stats(self) -> dict[str, int]:
        """Counts useful for progress output and sanity checks."""
        return {
            "acts": len(self.acts),
            "versions": len(self._versions),
            "provisions": len(self._provisions),
            "references": len(self._references),
            "targets": len(self._targeted),
            "amendments": len(self._amendments),
            "removed": len(self._removed),
            "created": len(self._created),
            "existing": len(self._existing),
        }


def build_graph(
    data_dir: Path,
    *,
    limit: int | None = None,
    amendment_limit: int | None = None,
    progress_stream: TextIO | None = None,
    with_acts: bool = True,
    with_metadata: bool = True,
) -> Graph:
    """Stream the dumps in ``data_dir`` and build the temporal graph.

    Args:
        data_dir: Directory with the ``00*.json.gz`` dumps.
        limit: Only load the first ``limit`` references.
        amendment_limit: Only load the first N amendment links (default: all).
        progress_stream: Where heartbeats go (for example ``sys.stderr``).
        with_acts: Load act citations/titles from 002.
        with_metadata: Load act lifetimes from 006.

    Returns:
        A finalized :class:`Graph`.
    """
    graph = Graph()
    if with_metadata and (data_dir / DATA_FILES["metadata"]).exists():
        meta = load_act_metadata(
            data_dir / DATA_FILES["metadata"],
            Progress("006 metadata", stream=progress_stream),
        )
        graph.acts.update(meta)
    if with_acts and (data_dir / DATA_FILES["acts"]).exists():
        acts = load_acts(
            data_dir / DATA_FILES["acts"],
            Progress("002 acts", stream=progress_stream),
        )
        for iri, act in acts.items():
            if iri in graph.acts:
                known = graph.acts[iri]
                graph.acts[iri] = Act(
                    eli=known.eli,
                    citation=known.citation or act.citation,
                    title=known.title or act.title,
                    effective_from=known.effective_from,
                    ended_at=known.ended_at,
                )
            else:
                graph.acts[iri] = act
    amendments_path = data_dir / DATA_FILES["amendments"]
    if amendments_path.exists():
        for link in load_amendments(
            amendments_path,
            Progress("007 amendments", stream=progress_stream),
            limit=amendment_limit,
        ):
            graph.add_amendment(link)
    references_path = data_dir / DATA_FILES["references"]
    if references_path.exists():
        for reference in load_references(
            references_path,
            Progress("008 references", stream=progress_stream),
            limit=limit,
        ):
            graph.add_reference(reference)
    graph.finalize()
    return graph


def iter_fragments(
    path: Path,
    progress: Progress | None = None,
) -> Iterator[Provision]:
    """Stream provisions (fragments) from 003, for existence checks."""
    for item in iter_items(path):
        iri = item.get("iri")
        if isinstance(iri, str):
            loc: FragmentLoc = split_fragment_iri(iri)
            yield Provision(iri=iri, act=loc.act, path=loc.path)
        if progress:
            progress.tick()


def collect_existing(
    data_dir: Path,
    graph: Graph,
    *,
    progress_stream: TextIO | None = None,
) -> None:
    """Register every fragment from 003 as an existing provision of ``graph``.

    This is optional: without it the graph only knows provisions mentioned in
    008/007.  It streams the 1.2 GB file, so call it deliberately.
    """
    path = data_dir / DATA_FILES["fragments"]
    if not path.exists():
        return
    graph.existence_loaded = True
    for provision in iter_fragments(path, Progress("003 fragments", stream=progress_stream)):
        graph.mark_existing(provision.iri)


def act_iri_of_version(version_iri: str) -> str | None:
    """Strip the date slot from a wording version IRI."""
    tokens = version_iri.split("/")
    if tokens and len(tokens[-1]) == 10:
        return "/".join(tokens[:-1])
    return version_iri
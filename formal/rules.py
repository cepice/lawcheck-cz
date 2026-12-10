"""A tiny pure-Python checker DSL over the temporal graph.

A rule is a function ``graph -> Iterable[Finding]`` registered under a name::

    @rule("self-reference", "A provision references itself")
    def self_reference(graph: Graph) -> Iterator[Finding]:
        for ref in graph.references:
            if ref.src in ref.targets:
                yield Finding(rule="self-reference", subject=ref.src, ...)

Run them with :func:`run_rules` (``names=("all",)`` runs every rule).
Nothing here needs Lean: findings are plain data and can later be exported to
any proof assistant.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field, replace
from typing import Literal

from .graph import Graph
from .model import REMOVING_INSTRUCTIONS, AmendmentLink, Reference

Severity = Literal["error", "warning", "info"]

Check = Callable[[Graph], Iterator["Finding"]]


@dataclass(frozen=True, slots=True)
class Finding:
    """One rule violation (or observation) about the graph."""

    rule: str
    subject: str
    message: str
    severity: Severity | None = None
    targets: tuple[str, ...] = ()
    date: str | None = None
    details: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, object]:
        """Serialize to a JSON-friendly dict."""
        return {
            "rule": self.rule,
            "severity": self.severity or "warning",
            "subject": self.subject,
            "targets": list(self.targets),
            "date": self.date,
            "message": self.message,
            "details": dict(self.details),
        }


@dataclass(frozen=True, slots=True)
class Rule:
    """A named check with documentation."""

    name: str
    description: str
    check: Check
    severity: Severity = "warning"


RULES: dict[str, Rule] = {}


def rule(
    name: str,
    description: str,
    severity: Severity = "warning",
) -> Callable[[Check], Check]:
    """Register a check under ``name`` and return it unchanged."""

    def register(check: Check) -> Check:
        if name in RULES:
            raise ValueError(f"duplicate rule {name!r}")
        RULES[name] = Rule(name=name, description=description, check=check, severity=severity)
        return check

    return register


def run_rules(
    graph: Graph,
    names: Iterable[str] = ("all",),
) -> Iterator[Finding]:
    """Run the named rules (``all`` = every registered rule) over ``graph``.

    Raises:
        KeyError: if a requested rule name is not registered.
    """
    requested = list(names) or ["all"]
    selected: list[Rule] = []
    for name in requested:
        if name == "all":
            selected = list(RULES.values())
            break
        selected.append(RULES[name])
    seen: set[str] = set()
    for selected_rule in selected:
        if selected_rule.name in seen:
            continue
        seen.add(selected_rule.name)
        for finding in selected_rule.check(graph):
            if finding.severity is None:
                finding = replace(finding, severity=selected_rule.severity)
            yield finding


def _source_date(graph: Graph, reference: Reference) -> str | None:
    return graph.version_date(reference.src)


@rule(
    "reference-to-repealed-target",
    "A reference points at a provision deleted by an amendment before the source wording.",
    severity="error",
)
def reference_to_repealed_target(graph: Graph) -> Iterator[Finding]:
    """Target fragment was deleted (ZRUSCAST/ZRUSPRED) no later than the source wording."""
    for reference in graph.references:
        source_date = _source_date(graph, reference)
        for target in reference.targets:
            removed_at = graph.removed_at(target)
            if removed_at is None:
                continue
            if source_date is None or removed_at <= source_date:
                yield Finding(
                    rule="reference-to-repealed-target",
                    subject=reference.src,
                    targets=(target,),
                    date=removed_at,
                    message=(
                        f"{reference.src} references {target}, deleted on {removed_at}"
                        + (f" (source wording {source_date})" if source_date else "")
                    ),
                    details={"citation": reference.citation_text, "kind": reference.kind},
                )


@rule(
    "reference-to-never-existent-target",
    "A reference points at a provision that never existed in any loaded wording.",
    severity="warning",
)
def reference_to_never_existent_target(graph: Graph) -> Iterator[Finding]:
    """Target is absent from 003 (when loaded) and never a source or amendment target.

    Without 003 existence data the rule degrades to a heuristic: a target that
    nothing else mentions.
    """
    for reference in graph.references:
        for target in reference.targets:
            if graph.is_existing(target) or graph.amendments_to(target):
                continue
            if graph.references_from(target):
                continue
            yield Finding(
                rule="reference-to-never-existent-target",
                subject=reference.src,
                targets=(target,),
                message=f"{reference.src} references {target}, which is unknown in the loaded data",
                details={
                    "citation": reference.citation_text,
                    "kind": reference.kind,
                    "verified_against_003": str(graph.existence_loaded),
                },
            )


@rule("self-reference", "A provision references itself (directly or via the same citation path).")
def self_reference(graph: Graph) -> Iterator[Finding]:
    """Source and target are the same fragment or the same act+path at another date."""
    for reference in graph.references:
        for target in reference.targets:
            same_fragment = target == reference.src
            same_path = (
                graph.act_key(target) == graph.act_key(reference.src)
                and graph.path_key(target) is not None
                and graph.path_key(target) == graph.path_key(reference.src)
            )
            if same_fragment or same_path:
                yield Finding(
                    rule="self-reference",
                    subject=reference.src,
                    targets=(target,),
                    severity="warning",
                    message=f"{reference.src} references itself ({target})",
                    details={"citation": reference.citation_text, "kind": reference.kind},
                )


@rule(
    "reference-to-ended-act",
    "A reference points into an act that ended before the referencing wording took effect.",
    severity="error",
)
def reference_to_ended_act(graph: Graph) -> Iterator[Finding]:
    """The target act's validity ended before the source wording version date."""
    for reference in graph.references:
        source_date = _source_date(graph, reference)
        if source_date is None:
            continue
        for target in reference.targets:
            ended_at = graph.act_ended_at(graph.act_key(target))
            if ended_at is not None and ended_at < source_date:
                yield Finding(
                    rule="reference-to-ended-act",
                    subject=reference.src,
                    targets=(target,),
                    date=ended_at,
                    message=(
                        f"{reference.src} ({source_date}) references {target} "
                        f"in an act ended on {ended_at}"
                    ),
                    details={"citation": reference.citation_text, "kind": reference.kind},
                )


@rule(
    "contradiction-candidate",
    "A fragment is deleted and re-inserted by amendments with one effective date.",
    severity="info",
)
def contradiction_candidate(graph: Graph) -> Iterator[Finding]:
    """Placeholder for norm-vs-norm contradiction detection.

    For now it only flags a structural smell: the same fragment is deleted
    (ZRUSCAST/ZRUSPRED) and inserted (VKLADA) with the same effective date,
    which usually means two amendments disagree.  A real contradiction check
    would have to compare the normative text of two provisions - that needs
    003 text plus a semantic comparison, or a Lean export of the rules.
    """
    by_target: dict[str, list[AmendmentLink]] = {}
    for link in graph.amendments:
        if link.target:
            by_target.setdefault(link.target, []).append(link)
    for target, links in by_target.items():
        dates = {link.effective_from for link in links}
        instructions = {link.instruction for link in links}
        if "VKLADA" in instructions and instructions & REMOVING_INSTRUCTIONS and len(dates) == 1:
            date = next(iter(dates))
            yield Finding(
                rule="contradiction-candidate",
                subject=target,
                targets=(target,),
                date=date,
                severity="info",
                message=f"{target} is deleted and re-inserted on the same effective date {date}",
            )


def rule_names() -> list[str]:
    """All registered rule names in registration order."""
    return list(RULES)
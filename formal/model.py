"""Typed data model for the Czech-law formalization layer.

The model mirrors the entities in the e-Sbírka open-data dumps but keeps only
what the temporal reference graph needs.  IRIs are opaque strings; helpers in
this module extract the act, wording version and citation path from fragment
IRIs such as::

    esel-esb:eli/cz/sb/1918/28/1918-11-09/dokument/norma/par_1/frag_263
"""

from __future__ import annotations

import re
from dataclasses import dataclass

AS_PUBLISHED = "0000-00-00"
"""Date slot meaning "as-published wording", not a real date."""

UNKNOWN_DATE_MIN_YEAR = 3000
"""Dates from this year on are open-ended sentinels, not real dates."""

_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
_FRAG_RE = re.compile(r"/frag_\d+$")

CREATING_INSTRUCTIONS = frozenset({"VKLADA"})
REMOVING_INSTRUCTIONS = frozenset({"ZRUSCAST", "ZRUSPRED"})
MODIFYING_INSTRUCTIONS = frozenset(
    {"UPRAVUJE", "OPRAVRED", "ZAMENUJE", "PRECISLUJE"}
)


def normalize_date(value: str | None) -> str | None:
    """Return a real ISO date, or None for unknown/sentinel values.

    None covers missing values, the 0000-00-00 as-published sentinel and
    open-ended sentinels (year >= 3000, "effective date not yet known").
    """
    if not value:
        return None
    match = _DATE_RE.match(value)
    if not match:
        return None
    year, month, day = (int(part) for part in match.groups())
    if year == 0 or year >= UNKNOWN_DATE_MIN_YEAR or month == 0 or day == 0:
        return None
    return value


def date_in_iri(iri: str | None) -> str | None:
    """Return the normalized date slot of an IRI, if its last token is a date."""
    if not iri:
        return None
    token = iri.rsplit("/", 1)[-1]
    return normalize_date(token) if _DATE_RE.match(token) else None


@dataclass(frozen=True, slots=True)
class FragmentLoc:
    """Act / wording version / citation path parsed out of a fragment IRI."""

    act: str | None
    version: str | None
    path: str | None
    date: str | None


def split_fragment_iri(iri: str | None) -> FragmentLoc:
    """Split a fragment IRI into act, wording version, citation path and date.

    Non-fragment IRIs (for example esel-esb:právní-akt-odkaz/42) yield a
    FragmentLoc with all fields set to None.
    """
    if not iri:
        return FragmentLoc(None, None, None, None)
    prefix, separator, path = iri.partition("/dokument/")
    if not separator:
        return FragmentLoc(None, None, None, None)
    tokens = prefix.split("/")
    version: str | None = None
    date: str | None = None
    if tokens and _DATE_RE.match(tokens[-1]):
        raw_date = tokens.pop()
        date = normalize_date(raw_date)
        version = "/".join(tokens) + "/" + raw_date
    act = "/".join(tokens) or None
    return FragmentLoc(act=act, version=version, path=path or None, date=date)


def provision_path_key(path: str | None) -> str | None:
    """Return a citation path without its technical frag_N suffix."""
    if not path:
        return None
    return _FRAG_RE.sub("", path)


@dataclass(slots=True)
class Act:
    """A legal act (one ELI, for example esel-esb:eli/cz/sb/1918/28)."""

    eli: str
    citation: str = ""
    title: str = ""
    effective_from: str | None = None
    ended_at: str | None = None


@dataclass(frozen=True, slots=True)
class Version:
    """One consolidated wording version of an act."""

    iri: str
    effective_from: str | None = None


@dataclass(frozen=True, slots=True)
class Provision:
    """A provision (fragment) inside a wording version."""

    iri: str
    act: str | None
    path: str | None


@dataclass(frozen=True, slots=True)
class Reference:
    """A cross-reference from one provision to zero or more target provisions."""

    src: str
    citation_text: str = ""
    kind: str = "NEZNAMY"
    targets: tuple[str, ...] = ()
    odkaz_id: int | None = None
    base: str | None = None
    external: bool = False
    requires_revision: bool = False


@dataclass(frozen=True, slots=True)
class AmendmentLink:
    """One consolidation link: an amendment fragment changed a target fragment."""

    novela: str | None
    source: str | None
    target: str | None
    instruction: str
    effective_from: str | None = None
"""Extract comparison evidence for a candidate pair without classifying it."""

from dataclasses import dataclass
from enum import Enum, auto

from rapidfuzz.distance import Levenshtein
from rapidfuzz.fuzz import ratio, token_sort_ratio

from reconciler.normalization import NormalizedRecord, expand_city_alias


class Comparison(Enum):
    AGREEMENT = auto()
    COMPATIBLE = auto()
    CONFLICT = auto()
    UNKNOWN = auto()


@dataclass(frozen=True, slots=True)
class PairFeatures:
    """Similarities range from 0 to 1; None means insufficient information."""

    full_name_similarity: float | None
    core_name_similarity: float | None
    token_similarity: float | None
    jurisdiction: Comparison
    legal_form: Comparison
    city: Comparison
    address: Comparison
    address_similarity: float | None
    incorporated: Comparison


def _compare_values(a: str | None, b: str | None) -> Comparison:
    if a is None or b is None:
        return Comparison.UNKNOWN
    return Comparison.AGREEMENT if a == b else Comparison.CONFLICT


def _compare_dates(a: NormalizedRecord, b: NormalizedRecord) -> Comparison:
    if a.year is None or b.year is None:
        return Comparison.UNKNOWN
    if a.year != b.year:
        return Comparison.CONFLICT
    if not a.possible_dates and not b.possible_dates:
        return Comparison.AGREEMENT
    if not a.possible_dates or not b.possible_dates:
        return Comparison.COMPATIBLE
    if len(a.possible_dates) == len(b.possible_dates) == 1:
        return Comparison.AGREEMENT if a.possible_dates == b.possible_dates else Comparison.CONFLICT
    if any(day in b.possible_dates for day in a.possible_dates):
        return Comparison.COMPATIBLE
    return Comparison.CONFLICT


def compare_records(a: NormalizedRecord, b: NormalizedRecord) -> PairFeatures:
    """Compare normalized fields; never use registry references or record IDs."""
    full_score = (
        ratio(a.full_name, b.full_name) / 100
        if a.full_name is not None and b.full_name is not None else None
    )
    core_score = token_score = None
    if a.core_name is not None and b.core_name is not None:
        core_score = Levenshtein.normalized_similarity(a.core_name, b.core_name)
        token_score = token_sort_ratio(a.core_name, b.core_name) / 100

    city = _compare_values(a.city, b.city)
    if city is Comparison.CONFLICT:
        # Use the other side's country only to interpret an otherwise ambiguous code.
        if a.jurisdiction is None and b.jurisdiction is not None:
            city = _compare_values(expand_city_alias(a.city, b.jurisdiction), b.city)
        elif b.jurisdiction is None and a.jurisdiction is not None:
            city = _compare_values(a.city, expand_city_alias(b.city, a.jurisdiction))

    address = _compare_values(a.address, b.address)
    address_score = None
    if a.address is not None and b.address is not None:
        address_score = token_sort_ratio(a.address, b.address) / 100
        if address is Comparison.CONFLICT and (
            (a.address in (a.city, b.city) and b.address.endswith(f" {a.address}"))
            or (b.address in (a.city, b.city) and a.address.endswith(f" {b.address}"))
        ):
            address = Comparison.COMPATIBLE

    return PairFeatures(
        full_name_similarity=full_score,
        core_name_similarity=core_score,
        token_similarity=token_score,
        jurisdiction=_compare_values(a.jurisdiction, b.jurisdiction),
        legal_form=_compare_values(a.legal_form, b.legal_form),
        city=city,
        address=address,
        address_similarity=address_score,
        incorporated=_compare_dates(a, b),
    )

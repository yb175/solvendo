"""Rules for accepting independently scored candidate pairs."""

from reconciler.similarity import Comparison, PairFeatures

_STRONG_NAME = 0.92
_ADDRESS_SUPPORTED_NAME = 0.82
_GUARDED_NAME = 0.95
_GUARDED_CORROBORATED_NAME = 0.86


def is_match(features: PairFeatures) -> bool:
    """Accept a pair only when the evidence meets one of the matching rules."""
    if Comparison.CONFLICT in (features.jurisdiction, features.incorporated):
        return False

    same_address = features.address is Comparison.AGREEMENT
    date_support = features.incorporated in (Comparison.AGREEMENT, Comparison.COMPATIBLE)
    if same_address and date_support:
        return True

    name = max(features.core_name_similarity or 0.0, features.token_similarity or 0.0)
    if same_address and name >= _ADDRESS_SUPPORTED_NAME:
        return True
    if features.legal_form is Comparison.CONFLICT:
        return False

    same_city = features.city is Comparison.AGREEMENT
    if name >= _STRONG_NAME and (same_city or date_support):
        return True
    if Comparison.CONFLICT in (features.city, features.address):
        return False
    if features.full_name_similarity == 1.0:
        return True

    if (
        features.jurisdiction is Comparison.AGREEMENT
        and features.legal_form is Comparison.AGREEMENT
    ):
        # Missing city/date is not a veto when other evidence agrees strongly.
        minimum = _GUARDED_CORROBORATED_NAME if same_city or date_support else _GUARDED_NAME
        return name >= minimum
    return False

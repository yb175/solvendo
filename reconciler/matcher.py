"""Baseline rules for accepting independently scored candidate pairs."""

from reconciler.similarity import Comparison, PairFeatures


_STRONG_NAME = 0.92
_ADDRESS_SUPPORTED_NAME = 0.82


def is_match(features: PairFeatures) -> bool:
    """Accept a pair only when the evidence meets one of the baseline rules."""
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
    return features.full_name_similarity == 1.0 and Comparison.CONFLICT not in (
        features.city, features.address
    )

"""Retrieve possible register B matches without scoring or classifying them."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

from reconciler.normalization import NormalizedRecord


Path = Literal["name", "token", "trigram", "metadata"]
Key = str | tuple[str, str, int]

# shortcut: fixed posting limit for name fragments; revisit with unseen recall and timing.
_MAX_FRAGMENT_POSTINGS = 150


def _keys(record: NormalizedRecord) -> dict[Path, set[Key]]:
    names: set[Key] = {name for name in (record.full_name, record.core_name) if name}
    metadata: set[Key] = {record.address} if record.address else set()
    if record.jurisdiction and record.city and record.year is not None:
        metadata.add((record.jurisdiction, record.city, record.year))
    return {
        "name": names,
        "token": set(record.tokens),
        "trigram": {
            word[i:i + 3] for word in record.tokens for i in range(len(word) - 2)
        },
        "metadata": metadata,
    }


@dataclass
class CandidateResult:
    by_path: dict[Path, set[str]]
    postings_visited: int

    @property
    def ids(self) -> set[str]:
        return set().union(*self.by_path.values())


class CandidateIndex:
    """Index B records and retrieve an independent candidate set for each path."""

    def __init__(self, records: Iterable[NormalizedRecord]) -> None:
        self._postings: dict[Path, dict[Key, list[str]]] = {
            "name": defaultdict(list),
            "token": defaultdict(list),
            "trigram": defaultdict(list),
            "metadata": defaultdict(list),
        }
        for record in records:
            for path, keys in _keys(record).items():
                for key in keys:
                    self._postings[path][key].append(record.raw.record_id)

    def search(self, record: NormalizedRecord) -> CandidateResult:
        by_path: dict[Path, set[str]] = {}
        visited = 0
        for path, keys in _keys(record).items():
            candidates: set[str] = set()
            postings = self._postings[path]
            for key in keys:
                ids = postings.get(key)
                if not ids:
                    continue
                if path in ("token", "trigram") and len(ids) > _MAX_FRAGMENT_POSTINGS:
                    continue
                visited += len(ids)
                candidates.update(ids)
            by_path[path] = candidates
        return CandidateResult(by_path, visited)

"""Keep original patch payloads while running an equality-only word sampler.

A local word escort lifted with the original conditional patch law is
neither full-patch powering nor canonical re-encoding of accepted text.
This adapter does not generate samples: the ordinary FIFO Oracle owns
all physical charging (including invalid and unread prefetched rows).
"""
from dataclasses import dataclass, field


@dataclass(frozen=True, eq=False)
class ProjectedMark:
    word: object
    patch: tuple = field(repr=False)
    row_id: int = field(repr=False)
    scope: object = field(repr=False)

    def __hash__(self):
        return hash(self.word)

    def __eq__(self, other):
        if not isinstance(other, ProjectedMark):
            return NotImplemented
        return self.word == other.word


class ProjectedPatchBackend:
    """Decorate backend.words, preserving each valid mark's own original row.

    Create a new decorator for each full-prefix stream. Actual sampling
    state, patch timing, microbatching, and invalid detection are unchanged.
    """
    def __init__(self, backend):
        self.backend = backend
        self.scope = object()
        self.rows = 0

    def __getattr__(self, name):
        return getattr(self.backend, name)

    def words(self, patches):
        labels = self.backend.words(patches)
        if len(labels) != len(patches):
            raise ValueError("projection did not return one label per row")
        first = self.rows
        self.rows += len(patches)
        return [None if word is None else
                ProjectedMark(word, tuple(patch), first + i, self.scope)
                for i, (patch, word) in enumerate(zip(patches, labels))]


def lift(oracle, sampler, rng, output_count):
    """Run an audited word-only sampler, returning its original proposal marks.

    The sampler must use equality/hash only and return the original object of
    each accepted proposal in ticket order. It must never return one proposal
    index twice. The same conditional patch distribution is then recovered
    for each accepted word with zero extra observations. Unexpected targets
    and programming errors never become a probabilistic abstention.
    """
    chosen = tuple(sampler(oracle, rng, output_count))
    if len(chosen) != output_count or any(not isinstance(x, ProjectedMark) for x in chosen):
        raise RuntimeError("word sampler did not deliver its original marked proposals")
    if any(x.scope is not chosen[0].scope for x in chosen):
        raise RuntimeError("word sampler mixed different conditional source streams")
    if len({x.row_id for x in chosen}) != output_count:
        raise RuntimeError("one original proposal was reused across output tickets")
    return chosen

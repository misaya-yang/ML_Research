"""Unknown-orientation construction from the separate-oracle-cost proof."""

from collections import Counter

from asymmetric import one
from sampler import _REJECT, sample_block, sample_product


class _Metered:
    def __init__(self, draw):
        self.draw = draw
        self.calls = 0

    def __call__(self, count):
        self.calls += count
        return self.draw(count)


def sample_with_fallback(draw_p, draw_q, rng):
    """Use fresh inputs on handoff. Return the label and both complete query bills."""
    p, q = _Metered(draw_p), _Metered(draw_q)

    def finish_with_balanced():
        label, _, _ = sample_product(p, q, rng)
        return label, p.calls, q.calls

    while True:
        x1, x2 = p(2)
        y1, y2 = q(2)
        x_repeats, y_repeats = x1 == x2, y1 == y2
        if x_repeats == y_repeats:
            return finish_with_balanced()
        narrow, wide, anchor = (p, q, x1) if x_repeats else (q, p, y1)
        if one(narrow) != anchor:
            return finish_with_balanced()
        labels = Counter()
        maximum = 0
        length = 0
        while True:
            label = one(wide)
            length += 1
            labels[label] += 1
            if labels[label] > maximum:
                maximum = labels[label]
                if one(narrow) != anchor:
                    return finish_with_balanced()
            if label == anchor:
                break
        width = 1 + max(Counter(wide(length)).values())
        result = sample_block(narrow, wide, rng, width, length)
        if result is not _REJECT:
            return result, p.calls, q.calls

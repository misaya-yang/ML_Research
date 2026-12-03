import json, numpy as np
def load(model):
    return json.load(open(f'data/laws_{model}.json'))
def law_array(prob, extra_labels=()):
    """returns labels list and prob array (no-answer samples become unique singleton labels)."""
    labels = list(prob['counts'].keys()); cnt = [prob['counts'][l] for l in labels]
    for i in range(prob['n_noans']):
        labels.append(f'<NOANS_{i}>'); cnt.append(1)
    p = np.array(cnt, float); p /= p.sum()
    return labels, p
def cdf_of(p):
    c = np.cumsum(p); c[-1] = 1.0; return c

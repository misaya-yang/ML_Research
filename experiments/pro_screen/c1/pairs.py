"""Generate strictly matched synthetic retrieval prompts from the frozen tokenizer."""

import hashlib
import random
from collections import Counter
from itertools import product

import numpy as np
from tokenizers import Tokenizer

from gates import MODEL_PATH


COLORS = "red blue green black white pink gold brown".split()
SIDES = "north south east west upper lower side high low top bottom near far middle front back".split()
PLACES = "cedar maple silver copper bronze stone water forest garden coast river cloud bridge harbor winter lake".split()
FILLER = ("morning weather station window garden coffee silver river velvet field light amber road stone "
          "paper table market cotton music winter summer letter candle wooden forest water planet ocean "
          "basket button pencil carpet metal brick glass apple clock wheel spring record window").split()


def sha256(value):
    return hashlib.sha256(value).hexdigest()


class Pairs:
    def __init__(self, path=MODEL_PATH):
        self.tok = Tokenizer.from_file(str(path / "tokenizer.json"))
        vocab = self.tok.get_vocab()
        self.colors = [self._word(w) for w in COLORS]
        self.pool = {}
        for w in sorted(set(FILLER)):
            whole = self._word(w)
            token = self.tok.id_to_token(whole)
            choices = []
            for cut in range(2, len(token)):
                left, right = token[:cut], token[cut:]
                if left in vocab and right in vocab:
                    score = (-min(cut - 1, len(right)), max(vocab[left], vocab[right]), cut)
                    choices.append((score, (vocab[left], vocab[right])))
            if choices:
                self.pool[w] = min(choices)[1]

    def _word(self, w):
        ids = self.tok.encode(" " + w, add_special_tokens=False).ids
        if len(ids) != 1:
            raise ValueError(f"Expected a single token for {w}")
        return ids[0]

    def make(self, seed, index, n_records, n_filler):
        rng = random.Random(seed + 1009 * index)
        side = list(SIDES)
        place = list(PLACES)
        rng.shuffle(side)
        rng.shuffle(place)
        # Use the smallest square grid covering the table to create partial-key collisions.
        width = int(np.ceil(np.sqrt(n_records)))
        keys = list(product(side[:width], place[:width]))
        rng.shuffle(keys)
        keys = keys[:n_records]
        pos = n_records // 3 + rng.randrange(max(1, n_records // 4))
        gold = (index + seed) % len(COLORS)
        vals = [rng.randrange(len(COLORS)) for _ in keys]
        vals[pos] = gold
        filler = rng.choices(list(self.pool), k=n_filler)
        selected = set(rng.sample(range(n_filler), n_filler // 2))
        header = ("Read the directory. Each entry maps a two-word place to one color. "
                  "Ignore the memo lines.\nDirectory:")
        note = "\nMemo:" + "".join(" " + w for w in filler) + "."
        lines = ["\n - " + " ".join(key) + " =" for key in keys]
        entries = [line + " " + COLORS[v] for line, v in zip(lines, vals)]
        first = header + "".join(entries[:pos])
        evidence = entries[pos]
        last = ("".join(entries[pos+1:]) + "\nLookup the exact entry for "
                + " ".join(keys[pos]) + ".\nThe listed color is")
        text = first + note + evidence + note + last
        raw = self.tok.encode(text, add_special_tokens=False)
        pre = len(first) + len("\nMemo:")
        post = pre + len(note) + len(evidence)
        anchors = {start: j for j, (start, end) in enumerate(raw.offsets)}
        memo_slots = []
        for start in (pre, post):
            slots = {}
            for j, word in enumerate(filler):
                offset = anchors[start]
                assert raw.ids[offset] == self._word(word)
                slots[offset] = (j, word)
                start += len(word) + 1
            memo_slots.append(slots)
        evidence_end = len(first) + len(note) + len(evidence)
        fact_ix = next(j for j, (_, end) in enumerate(raw.offsets) if end == evidence_end)
        assert raw.ids[fact_ix] == self.colors[gold]
        variants = {}
        for name, slots in zip(("pre", "post"), memo_slots):
            ids, split_flags, span, age = [], [], [], []
            fact_index = None
            for j, tid in enumerate(raw.ids):
                split = j in slots and slots[j][0] in selected
                pieces = self.pool[slots[j][1]] if split else (tid,)
                if j == fact_ix:
                    fact_index = len(ids)
                ids.extend(pieces)
                split_flags.extend([int(split)] * len(pieces))
                span.extend([j in slots] * len(pieces))
                age.extend([j > fact_ix] * len(pieces))
            assert self.tok.decode(ids, skip_special_tokens=False).encode() == text.encode()
            variants[name] = {"ids": ids, "split": split_flags, "span": span,
                              "age": age, "fact": fact_index}
        assert len(variants["pre"]["ids"]) == len(variants["post"]["ids"])
        assert Counter(variants["pre"]["ids"]) == Counter(variants["post"]["ids"])
        assert variants["pre"]["fact"] - variants["post"]["fact"] == len(selected)
        native = {"ids": raw.ids, "split": [0] * len(raw.ids), "span": [False] * len(raw.ids),
                  "age": [j > fact_ix for j in range(len(raw.ids))], "fact": fact_ix}
        blank = {**native, "ids": list(native["ids"])}
        blank["ids"][fact_ix] = self._word("unknown")
        return {"index": index, "seed": seed, "n_records": n_records, "n_filler": n_filler,
                "key": keys[pos], "gold": gold, "text": text, "native": native, "blank": blank,
                "sha256": sha256(text.encode()), **variants}


def masks(example, variant, lam, shuffled=False):
    row = example[variant]
    selected = np.array(row["split"])
    if shuffled:
        # Preserve duration and split-coefficient histogram, including its location
        # relative to the evidence, while breaking word-to-coefficient alignment.
        positions = np.flatnonzero(row["span"])
        rng = np.random.default_rng(example["seed"] + 17389 * example["index"] + 41413)
        selected[positions] = rng.permutation(selected[positions])
    return np.where(selected, 2.0 ** (-lam), 1.0).tolist()

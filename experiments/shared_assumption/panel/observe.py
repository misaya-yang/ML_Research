"""Observe real objects, holding references live. Only within-trace equality is portable."""

import copy
import itertools
import json
import platform
import secrets
from unittest.mock import sentinel


def anonymize(objects):
    table = {}
    result = []
    for obj in objects:
        key = id(obj)
        if key not in table:
            alias = secrets.token_hex(8)
            while alias in table.values():
                alias = secrets.token_hex(8)
            table[key] = alias
        result.append(table[key])
    return result


marker = sentinel.comparison_marker
parent, sibling = itertools.tee([object(), object(), object()])
child, other = itertools.tee(parent)
traces = {
    "S": anonymize([marker, sentinel.comparison_marker, copy.copy(marker), sentinel.other_marker]),
    "T": anonymize([next(child), next(parent), next(sibling)]),
}
print(json.dumps({"python": platform.python_version(), "traces": traces}, indent=2))

"""Select a missing documented formatter representation using scripts and writer docs only."""

import ast
from collections import defaultdict
import json
from pathlib import Path
import re
import sys


def select(scripts, docs):
    seen = defaultdict(set)
    for source in scripts:
        tree = ast.parse(source)
        definitions = defaultdict(list)
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                definitions[node.targets[0].id].append(node.value)
        for call in ast.walk(tree):
            if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Attribute) or call.func.attr != "write":
                continue
            for kw in call.keywords:
                value = kw.value
                if isinstance(value, ast.Name):
                    choices = definitions[value.id]
                    value = choices[0] if len(choices) == 1 else None
                if not isinstance(value, ast.Dict):
                    continue
                for item in value.values:
                    if isinstance(item, ast.Lambda):
                        seen[kw.arg].add("callable")
                    elif isinstance(item, ast.Constant) and isinstance(item.value, str):
                        seen[kw.arg].add("string")
                    else:
                        seen[kw.arg].add("other")
    headings = list(re.finditer(r"^\*\*(\w+)\*\*\s*:", docs, re.M))
    suggestions = []
    for i, head in enumerate(headings):
        key = head[1]
        if seen.get(key) != {"callable"}:
            continue
        stop = headings[i+1].start() if i+1 < len(headings) else len(docs)
        paragraph = " ".join(docs[head.end():stop].split())
        # Require explicit type-conditional language. Merely producing a string
        # is insufficient evidence that the parameter accepts strings.
        string_ok = re.search(r"\bif (?:the [\w -]+|it) is (?:a )?string(?:-like)?\b", paragraph, re.I)
        callable_ok = re.search(r"\bif (?:the [\w -]+|it) is (?:a )?callable\b", paragraph, re.I)
        if string_ok and callable_ok:
            suggestions.append({"argument": key, "observed": "callable", "query": "string",
                                "documentation_line": docs.count("\n", 0, head.start())+1})
    return suggestions


if __name__ == "__main__":
    # The selector receives only the source strings, without author grades,
    # candidate patches, execution outputs or candidate identities.
    scripts = [x["test"] for x in json.loads(Path(sys.argv[1]).read_bytes())["test_data"]]
    document = Path(sys.argv[2]).read_text()
    print(json.dumps(select(scripts, document), indent=2))

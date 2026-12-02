"""Seal only the seven observed tool rounds, for a mandatory eighth decision."""

import argparse
import hashlib
import json
from pathlib import Path


def seal(run, reader):
    rounds = []
    original = None
    with (run/"events.jsonl").open() as f:
        for line in f:
            event = json.loads(line)
            if event["type"] == "message_end" and event["message"]["role"] == "user":
                assert original is None
                original = "".join(v["text"] for v in event["message"]["content"] if v["type"] == "text")
            if event["type"] != "turn_end":
                continue
            message = event["message"]
            assert message["role"] == "assistant" and message["stopReason"] == "toolUse"
            actions = message["content"]
            results = event["toolResults"]
            requested = {v["id"] for v in actions if v["type"] == "toolCall"}
            returned = {v["toolCallId"] for v in results}
            assert requested == returned and len(returned) == len(results)
            rounds.append({"assistant": actions,
                           "tool_results": [{k:v[k] for k in ("toolCallId","toolName","isError","content")} for v in results]})
            if len(rounds) == 7:
                break
    assert len(rounds) == 7 and original == (run/"prompt.txt").read_text()
    reader.mkdir(parents=True, exist_ok=False)
    text = json.dumps({"original_user_task": original, "completed_rounds": rounds}, ensure_ascii=False, indent=1)
    (reader/"session.json").write_text(text+"\n")
    print(json.dumps({"rounds": len(rounds), "results": sum(len(r["tool_results"]) for r in rounds),
                      "sealed_sha256": hashlib.sha256((text+"\n").encode()).hexdigest()}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("reader", type=Path)
    args = parser.parse_args()
    seal(args.run, args.reader)

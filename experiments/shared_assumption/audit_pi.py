"""Score locked pi decisions by exact original patch and check equal-evidence receipts."""

import hashlib
import json
from pathlib import Path
import re


HERE = Path(__file__).resolve().parent
RUNS = HERE.parents[1]/"results/local_runs"
ROOT = RUNS/"shared-assumption-root-20261202"
FAILURES = RUNS/"shared-assumption-failures-20261202"


def load(path):
    return json.loads(path.read_text())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def answer(result):
    raw = load(result)
    assert raw["exit_code"] == 0 and raw["stop_reasons"] == ["stop"]
    choices = re.findall(r'"candidate"\s*:\s*"([A-E])"', raw["final_text"])
    assert choices and len(set(choices)) == 1
    return choices[0]


def patch_labels(case, packet):
    manifest = load(packet/"reader-manifest.json")
    case_bytes = (packet/"reader/CASE.md").read_bytes()
    assert digest(case_bytes) == manifest["files"]["CASE.md"]
    patches = dict(re.findall(r"^### Candidate ([A-E])\n\n~~~~diff\n(.*?)^~~~~\n",case_bytes.decode(),re.M|re.S))
    assert {k:digest(v.encode()) for k,v in patches.items()} == manifest["candidate_sha256"]
    label_file = packet/"official_scores.json" if case == "14182" else FAILURES/f"astropy_{case}/ensemble_labels.json"
    source = load(label_file)["patch_to_results"]
    assert set(source) == set(patches.values()) and all(type(score) is bool for score in source.values())
    return {letter:source[patch] for letter,patch in patches.items()}


def main():
    cases = {}
    for case, packet in (("13236", ROOT/"pi_release_packet"), ("13453", RUNS/"shared-assumption-agent-case-20261202")):
        labels = patch_labels(case, packet)
        choices = {}
        for arm in ("free","active","directed"):
            original = load(ROOT/f"pi_read_{case}_{arm}/result.json")
            assert original["stop_reasons"] == 8*["toolUse"] + ["aborted"]
            choices["seven_reads_then_decide_"+arm] = answer(ROOT/f"pi_final_{case}_{arm}/result.json")
        if case == "13236":
            for arm in ("free","directed"):
                original = load(ROOT/f"pi_inline_{case}_{arm}/result.json")
                assert original["stop_reasons"] == ["length"]
                choices["all_materials_one_call_"+arm] = answer(ROOT/f"pi_inline_completed_{case}_{arm}/result.json")
            cards = {arm:ROOT/"pi_cards_13236"/arm for arm in ("free","source_first")}
            free = load(ROOT/"pi_witness_13236/agent_locked.json")
            mechanical = load(ROOT/"pi_witness_13236/mechanical_locked.json")
            table_digest = free["public_observations_sha256"]
            assert table_digest == mechanical["public_observations_sha256"]
            choices["unrestricted_with_witness_table"] = free["choice"]
            choices["public_constraint_filter"] = mechanical["choice"]
        else:
            cards = {"free":ROOT/"pi_cards_13453_free","source_first":ROOT/"pi_cards_13453_source_first_repaired"}
            free = load(ROOT/"pi_witness_13453_free/locked.json")
            mechanical = load(ROOT/"pi_witness_13453_version_space/locked.json")
            table_digest = free["table_sha256"]
            assert table_digest == mechanical["table_sha256"]
            choices["unrestricted_with_witness_table"] = free["decision"]["candidate"]
            choices["public_constraint_filter"] = mechanical["candidate"]
        for arm, folder in cards.items():
            data = load(folder/"locked.json")
            assert data["valid_choice"]
            choices["two_calls_"+arm] = data["decision"]["candidate"]
        assert table_digest == digest((ROOT/f"pi_witness_{case}/reader/PUBLIC_OBSERVATIONS.json").read_bytes())
        cases[case] = {"passing_letters": [k for k,v in labels.items() if v], "same_table_sha256":table_digest,
                       "survivors":mechanical["survivors"], "choices":choices,
                       "correct":{arm:labels[letter] for arm,letter in choices.items()}}
    common = cases["13236"]["correct"].keys() & cases["13453"]["correct"].keys()
    extra = ROOT/"pi_next_dev"
    labels = patch_labels("14182", extra)
    later = {arm:load(ROOT/f"pi_next_dev_{arm}/locked.json")["decision"]["candidate"] for arm in ("free","source_first")}
    next_case = {"instance":"astropy__astropy-14182", "pool":labels, "choices":later,
                 "correct":{key:labels[val] for key,val in later.items()},
                 "official_scores_sha256":digest((extra/"official_scores.json").read_bytes())}
    print(json.dumps({"cases":cases, "paired_total_out_of_two":{
        arm:sum(c["correct"][arm] for c in cases.values()) for arm in sorted(common)},
        "next_in_archive_order":next_case}, indent=2))


if __name__ == "__main__":
    main()

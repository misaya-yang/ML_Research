import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bank_common import guard, recover


def test_unterminated_or_partial_final_line():
    ids = ["a", "b"]
    def line(pid, i):
        return json.dumps(dict(row_index=i, problem_id=pid, manifest_sha="abc")).encode()
    first = line("a",0)+b"\n"+line("a",1)+b"\n"
    with TemporaryDirectory(dir=guard.RUNS/"analysis/bootstrap") as tmp:
        f = Path(tmp)/"rows.jsonl"
        for tail in [line("b",0)+b"\n"+line("b",1), line("b",0)[:7], line("b",0)+b"\n"]:
            f.write_bytes(first+tail)
            assert recover(f,ids,2,"abc",True) == 1 and f.read_bytes() == first
        valid = first+line("b",0)+b"\n"+line("b",1)+b"\n"
        f.write_bytes(valid)
        assert recover(f,ids,2,"abc",True) == 2 and f.read_bytes() == valid


if __name__ == "__main__":
    test_unterminated_or_partial_final_line()

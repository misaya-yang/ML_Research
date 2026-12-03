"""Unlabelled population sizes from a server-side filter which returns zero rows."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def cell(item):
    repo, year, cache = item
    assert "'" not in repo and year.isdigit()
    path = cache/(repo.replace("/", "_")+"-"+year+".json")
    if path.is_file():
        record = json.loads(path.read_text())
        assert record[:2] == [repo, year] and type(record[2]) is int
        return tuple(record)
    terms = [f"\"repo\" = '{repo}'", f"\"created_at\" >= '{year}-01-01'", f"\"created_at\" < '{int(year)+1}-01-01'"]
    for attempt in range(3):
        try:
            where = " AND ".join(terms[attempt:] + terms[:attempt])
            params = {"dataset": "princeton-nlp/SWE-bench_Verified", "config": "default", "split": "test",
                      "where": where, "length": 0, "offset": 500}
            with urlopen(Request("https://datasets-server.huggingface.co/filter?"+urlencode(params),
                                 headers={"User-Agent": "zero-row-population-count"}), timeout=16) as f:
                answer = json.load(f)
            break
        except (TimeoutError, URLError) as exc:
            if attempt == 2 or (isinstance(exc, HTTPError) and exc.code not in (429, 500, 502, 503, 504)):
                raise
            sleep(attempt+1)
    assert answer["rows"] == [] and answer["partial"] is False
    n = answer["num_rows_total"]
    assert type(n) is int and 0 <= n <= 500
    path.write_text(json.dumps([repo,year,n]))
    return repo, year, n


def population(counts, cache):
    cache.mkdir(parents=True, exist_ok=True)
    repo, year = counts["grouped"]["repo"], counts["grouped"]["year"]
    rkeys = sorted(set(repo)-{"pooled_small"})
    ykeys = sorted(set(year)-{"pooled_small"})
    matrix = {r: {} for r in repo}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for r, y, n in pool.map(cell, [(r, y, cache) for r in rkeys for y in ykeys]):
            matrix[r][y] = n
    for r in rkeys:
        matrix[r]["pooled_small"] = repo[r]["total"]-sum(matrix[r].values())
    for y in year:
        matrix["pooled_small"][y] = year[y]["total"]-sum(matrix[r][y] for r in rkeys)
    assert all(sum(matrix[r].values()) == repo[r]["total"] and min(matrix[r].values()) >= 0 for r in repo)
    assert all(sum(matrix[r][y] for r in repo) == year[y]["total"] for y in year)
    return {"query": "SWE-bench_Verified/default/test, length=0, offset=500",
            "returned_instance_rows": 0, "num_count_queries": len(rkeys)*len(ykeys), "cell_sizes": matrix}


if __name__ == "__main__":
    print(json.dumps(population(json.loads(Path(sys.argv[1]).read_bytes()), Path(sys.argv[2])), indent=2, sort_keys=True))

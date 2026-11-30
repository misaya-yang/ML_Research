"""Register study inputs, forecast and audit in temporal order."""
import argparse
from study import CAP, DESIGN, LEDGER, OLD_SRC, REPO, RUN, STATE, WAVE, WS, finished, log, now, protocol, read, relative, sha, write


def lock(key):
    protocol()
    if key=="code":
        finished("wavedesign");finished("capacity")
        paths=[WS/"src"/(s+".py") for s in ("study","job","capacity","decision","certificate","wave_data","wavejudge","main_wave","seal")]
        paths.extend([RUN/"audit/code_review.json",OLD_SRC/"forecast.py",WAVE/"discovery_quality.json",DESIGN/"wave_source.json"])
        target=DESIGN/"code_lock.json"
    else:
        finished("wavefit")
        paths=[WAVE/n for n in ("design.json","A.npz","B.npz","forecast.json","shortlist.csv","order.json")]
        paths.append(DESIGN/"code_lock.json");target=WAVE/"FORECAST_LOCK.json"
    files={relative(p):sha(p) for p in paths}
    if target.exists():
        if read(target)["files"]!=files or sha(target) not in LEDGER.read_text():raise ValueError("Refuse to change frozen inputs")
        return
    write(target,dict(utc=now().isoformat(),protocol_sha256=sha(WS/"PREREG_GATES.json"),files=files),immutable=True)
    log(key+" FROZEN",[relative(target)+" SHA-256 "+sha(target),*[f+" SHA-256 "+d for f,d in files.items()]])
    if key=="code":
        s=read(STATE);d=read(WAVE/"design.json")
        cfg=protocol()["wave"]
        if len(d["models"])<cfg["minimal_geometry"]["minimum_models"] or d["novelty"]["exact_or_embedded_conflicts"]:raise ValueError("G0 data geometry")
        s["gates"]["G0"]=dict(verdict="PASS",utc=now().isoformat(),path=relative(target),sha256=sha(target));s["phase"]="prospective forecasting"
        write(STATE,s);log("G0 PASS",[relative(target)+" SHA-256 "+sha(target),"Time-separated item identities and historical source grade coverage verified; paired model and certificate code reviewed."])
    print(key,sha(target))


if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("key",choices=("code","forecasts"));lock(ap.parse_args().key)

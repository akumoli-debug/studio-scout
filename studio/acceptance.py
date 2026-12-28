"""No game files. Exercise a fixed input trace against a fictional build specification."""
from datetime import date
from copy import deepcopy
from . import deals, review, sim

def replay(record):
    """A deterministic position trace with no engine dependency or executable inputs."""
    position = record["start"]
    sequence = []
    for delta in record["input"]:
        position += delta
        sequence.append(position)
    return sequence

def check(row, manifest, record):
    result = deals.rights(row, manifest)
    if not result["simulation"] or result["status"] != "review":
        return {"status":"skipped", "reason":"This drill requires a complete fictional schedule."}
    if {f["revision"] for f in manifest["files"]} != {record.get("revision")}:
        return {"status":"mismatch", "reason":"Build differs from the approved schedule."}
    if (type(record.get("start")) is not int or any(not isinstance(record.get(k),list)
        or not record[k] or not all(type(n) is int for n in record[k]) for k in ("input","expected"))):
        return {"status":"mismatch", "reason":"Trace is incomplete."}
    first, second = replay(record), replay(record)
    return {**record, "actual": first, "repeat": second,
            "status": "reproduced" if first == second == record["expected"] else "mismatch"}

def scenarios():
    row, m = sim.load("scope.json"), sim.load("manifest.json")
    missing, mixed = deepcopy(m), deepcopy(m)
    next(f for f in missing["files"] if f["kind"]=="art")["cleared"]=False
    mixed["files"][1]["revision"]="demo-r0"
    blocked = dict(m,authority=False)
    results = {k:deals.rights(row,case,use) for k,case,use in [
        ("Missing art rights",missing,"evaluation"),("Mixed revisions",mixed,"evaluation"),
        ("Private evaluation",m,"evaluation"),("No signing authority",blocked,"evaluation"),
        ("Training requested",m,"training"),("Client transfer requested",m,"client_transfer")]}
    trace = sim.load("trace.json")
    return {"cases":results, "trace":check(row,m,trace),
            "failed_trace":check(row,m,dict(trace,expected=[0]*len(trace["input"]))),
            "purchase_count":0,"human_review_required":True}

if __name__=="__main__":
    out=scenarios()
    review.write("demo/rights.json",out)
    for k,v in out["cases"].items():print(k,v["status"],v["next_step"])
    print("Replay",out["trace"])

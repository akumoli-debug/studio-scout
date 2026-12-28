"""Rebuild the read-only public publisher screen. No browser or provider calls."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
MAXIMA = ({0, 4, 6, 10}, {0, 1, 3}, {0, 1, 3}, {0, 1, 2}, {0, 1})


def verify(url):
    p = urlsplit(url)
    if (p.scheme != "https" or not p.hostname or p.username is not None or p.port not in (None,443)
            or any(c in url for c in '<>"\\ \n\r') or "github" in p.hostname):
        raise ValueError("Use a public HTTPS source.")


def rank(data):
    """Apply the stated review rubric to manual evidence annotations, never to a company name."""
    if data.get("namespace") != "public_research":
        raise ValueError("Research only.")
    rows = data["companies"]
    if sum(n for k,n in data["counts"].items() if k != "links") + len(rows) != data["counts"]["links"]:
        raise ValueError("The screening flow does not balance.")
    if len({urlsplit(r["home"]).hostname.removeprefix("www.") for r in rows}) != len(rows):
        raise ValueError("Duplicate website.")
    matched = []
    for r in rows:
        verify(r["home"])
        if "follow" not in r:
            continue
        if not 0 <= r["follow"] <= 6:
            raise ValueError("Check result count.")
        if set("sb").issubset(r["topics"]):
            verify(r["reference"])
            matched.append(r["review"])
    if not matched:
        raise ValueError("Missing cross-checks.")
    candidates = data["candidates"]
    for r in candidates + data["compare"]:
        for url in ([r["viaUrl"]] + [u for _,u in r["refs"]] if "viaUrl" in r else [r["url"]]):
            verify(url)
        points = r["points"]
        if points is None and "viaUrl" not in r:
            continue
        if len(points) != 5 or any(type(p) is not int or p not in a for p,a in zip(points,MAXIMA)):
            raise ValueError("Invalid evidence grade.")
        if points[4] and points[1:3] != [3,3]:
            raise ValueError("Named pair needs both file types.")
        r["total"] = sum(points)
    if len(candidates) != 10 or len({r["org"].casefold() for r in candidates}) != 10:
        raise ValueError("Review ten different organizations.")
    ranked = sorted(candidates,key=lambda r:(-r["total"],r["priority"]))
    if max(r.get("total",0) for r in data["compare"]) >= ranked[-1]["total"]:
        raise ValueError("Recheck the cutoff and ties.")
    for i,r in enumerate(ranked,1):
        r["rank"] = i
    data["candidates"] = ranked
    data["groups"] = []
    for cohort in ("direct","indirect","other"):
        group = [r for r in rows if r["cohort"]==cohort]
        sampled = [r for r in group if "follow" in r]
        data["groups"].append(dict(group=cohort, sites=len(group), selected=len(sampled),
                                   covered=sum(bool(r["follow"]) for r in sampled),
                                   excerpts=sum(r["follow"] for r in sampled),
                                   paired=sum("review" in r for r in sampled)))
    return data


def build(destination):
    data = rank(json.loads((ROOT/"research.json").read_text(encoding="utf-8")))
    template = (ROOT/"report.html.in").read_text(encoding="utf-8")
    encoded = json.dumps(data, ensure_ascii=True, separators=(",",":"),allow_nan=False)
    html = template.replace("__PUBLISHER_DATA__",encoded.replace("<",r"\u003c").replace(">",r"\u003e"))
    destination = Path(destination).resolve()
    if not destination.is_relative_to(ROOT) and destination.is_relative_to(ROOT.parent):
        raise ValueError("Keep the screen separate from demo and operator files.")
    destination.mkdir(parents=True,exist_ok=False)
    (destination/"Publishers.html").write_text(html,encoding="utf-8")
    print("Public research, sorted for review. No offers confirmed.")
    print(*data["groups"],sep="\n")
    print(destination/"Publishers.html")


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    build(parser.parse_args().out)

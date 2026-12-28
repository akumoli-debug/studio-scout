"""Reproduce a fictional visual regression without loading external game code."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from .ferry import crossing, repairs

REVISION = "night-ferry-2"
SCENE = dict(start=4, waypoint=50, pier=113, width=153, height=60, deck=38, water=36)
TRACE = dict(event="SEND_FERRY", ticks=60)
RETURN = dict(event="RETURN_TO_WEST", ticks=60)
# Pinned independently of the docking checks so changes to shared motion are visible.
CONTROL_HASH = "49f98c6e07bc9c0ef2ad73b77b10d4def5db43a899247820654c0b54f12ec708"
TASK = """Night Ferry · fictional regression

Run python3 -B crossing.py. The reported export lands four pixels short.
Repair landing() so the ferry first reaches the pier on tick 60 without
overlap. Preserve the art, scene, replay, arrival time and return voyage.
"""


def _sprite(left, hull, right):
    rows = ["....CCCC", "....CCCC", ".." + "C" * (hull - 6),
            "H" * hull, "." + "H" * (hull - 2), ".." + "H" * (hull - 4)]
    return dict(left=left, rows=["." * left + r.ljust(hull + right, ".") for r in rows])


def _cases():
    public = dict(original=_sprite(0, 51, 0), reported=_sprite(0, 51, 4))
    private = dict(alternate=_sprite(3, 51, 7), narrow=_sprite(4, 45, 18), wide=_sprite(4, 56, 7))
    return public, private


def _measure(frames):
    """Read the pier and the visible hull on its scanline from rendered pixels."""
    digest = sha256()
    gaps = []
    for tick, frame in enumerate(frames):
        digest.update(("\n".join(frame) + "\n").encode("ascii"))
        if tick == 0:
            deck = next(i for i, row in enumerate(frame) if "P" in row)
            pier = frame[deck].index("P")
        gaps.append(pier - frame[deck].rindex("H") - 1)
    return dict(ticks=len(gaps) - 1, gap=gaps[-1], frames_sha256=digest.hexdigest(),
                first_contact=next((i for i, gap in enumerate(gaps) if gap <= 0), None))


def _trial(rule, exports):
    cases = {}
    for label, sprite in exports.items():
        result = _measure(crossing.replay(sprite, SCENE, TRACE, rule))
        result["passed"] = result["ticks"] == result["first_contact"] == 60 and result["gap"] == 0
        cases[label] = result
    control = _measure(crossing.replay(exports["original"], SCENE, RETURN, rule))
    return dict(cases=cases, return_sha256=control["frames_sha256"])


def _encode(data):
    return (json.dumps(data, sort_keys=True, indent=2) + "\n").encode("utf-8")


def _bundle():
    public, private = _cases()
    files = {
        "solver/TASK.md": TASK.encode("utf-8"),
        "solver/crossing.py": Path(crossing.__file__).read_bytes(),
        "solver/art.json": _encode(public),
        "solver/layout.json": _encode(SCENE),
        "solver/trace.json": _encode(TRACE),
        "reviewer/held_out.json": _encode(private),
        "reviewer/control.json": _encode(dict(trace=RETURN, frames_sha256=CONTROL_HASH)),
        "reviewer/repairs.py": Path(repairs.__file__).read_bytes(),
    }
    manifest = dict(revision=REVISION, runner_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    files={name: sha256(content).hexdigest() for name, content in files.items()})
    files["reviewer/manifest.json"] = _encode(manifest)
    rules = dict(pre_fix=crossing.landing, shift_four=repairs.shift_four,
                 fixed_51=repairs.fixed_51, reference=repairs.reference)
    runs = [{key: _trial(rule, {**public, **private}) for key, rule in rules.items()}
            for _ in range(2)]
    repeatable = runs[0] == runs[1]
    control = all(r["return_sha256"] == CONTROL_HASH for run in runs for r in run.values())
    passes = {k: sum(c["passed"] for c in v["cases"].values()) for k, v in runs[0].items()}
    checks = len(public) + len(private)
    verified = (repeatable and control and runs[0]["pre_fix"]["cases"]["reported"]["gap"] == 4
                and passes == dict(pre_fix=1, shift_four=1, fixed_51=3, reference=checks))
    result = dict(namespace="simulation", synthetic=True, revision=REVISION, human_review_required=True,
                  manifest_sha256=sha256(files["reviewer/manifest.json"]).hexdigest(),
                  checks=checks, passes=passes, repeatable=repeatable, control_unchanged=control,
                  status="verified" if verified else "failed", runs=runs)
    files["reviewer/receipt.json"] = _encode(result)
    return result, files


def audit():
    """Return a simulation receipt only. No operator decision can be made here."""
    return _bundle()[0]


def build(destination):
    """Write a new, isolated exercise. The solver directory is self-contained."""
    root = Path(destination)
    result, files = _bundle()
    root.mkdir(parents=True, exist_ok=False)
    for name, data in files.items():
        path = root / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(data)
    return result


def verify(destination):
    """Compare to a fresh run of the installed fixtures. Never execute bundle code."""
    root = Path(destination)
    result, files = _bundle()
    if root.is_symlink() or not root.is_dir() or {p.name for p in root.iterdir()} != {"solver", "reviewer"}:
        raise ValueError("Expected a complete Night Ferry bundle.")
    for group in ("solver", "reviewer"):
        folder = root / group
        expected = {Path(k).name for k in files if k.startswith(group + "/")}
        if folder.is_symlink() or not folder.is_dir() or {p.name for p in folder.iterdir()} != expected:
            raise ValueError(f"Unexpected contents in {group}.")
    for name, data in files.items():
        path = root / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size != len(data) or path.read_bytes() != data:
            raise ValueError(f"Mismatch in {name}.")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path)
    mode.add_argument("--verify", type=Path)
    args = parser.parse_args()
    try:
        receipt = build(args.out) if args.out else verify(args.verify)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps({key: val for key, val in receipt.items() if key != "runs"}, indent=2))
    raise SystemExit(receipt["status"] != "verified")

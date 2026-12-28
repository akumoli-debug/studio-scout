"""Local, append-only suppression register. Only opaque identity digests leave the case."""
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import unicodedata

from . import clock


def _root():
    # Avoid a circular import during policy initialization. Temporary case roots
    # also get independent registers for rehearsals and tests.
    module = sys.modules.get(__package__+".checkpoints")
    return getattr(module,"ROOT",Path(__file__).resolve().parents[1]/"private"/"cases")


def keys(row):
    from .deals import _company, _host
    tokens = set()
    for field in ("studio", "legal_entity"):
        if isinstance(row.get(field),str) and (value := _company(row[field])):
            tokens.add("company:"+value)
    if isinstance(row.get("studio_aliases"),list):
        for alias in row["studio_aliases"]:
            if isinstance(alias,str) and (value := _company(alias)):
                tokens.add("company:"+value)
    for field in ("domain","source_contact","official_url"):
        value = row.get(field)
        if not isinstance(value,str):
            continue
        host = value if field=="domain" else _host(value)
        domain = unicodedata.normalize("NFKC",host).strip().casefold().removeprefix("www.").rstrip(".")
        if domain and domain not in {"store.steampowered.com","store.epicgames.com"}:
            tokens.add("domain:"+domain)
    ref = row.get("recipient_ref")
    if isinstance(ref,str) and ref.strip():
        tokens.add("recipient:"+unicodedata.normalize("NFKC",ref).strip().casefold())
    # A partner refusal applies to that person across mandates. Never add
    # this key to a studio identity, which would merge different clients.
    if isinstance(row.get("freelancer_ref"),str) and re.fullmatch(r"freelancer-[1-9][0-9]{0,8}",row["freelancer_ref"]):
        tokens.add("freelancer:"+row["freelancer_ref"])
    return {hashlib.sha256(v.encode()).hexdigest() for v in tokens}


def _path():
    folder = _root().parent
    path = folder/"suppression.jsonl"
    if folder.is_symlink() or path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError("suppression.jsonl path requires a local regular register.")
    return path


def _known(path):
    if not path.exists():
        return set()
    found = set()
    try:
        with path.open(encoding="utf-8") as file:
            for line in file:
                event = json.loads(line)
                if (not isinstance(event,dict) or set(event)!={"at","keys"} or
                        not isinstance(event["keys"],list) or not event["keys"] or
                        not all(isinstance(k,str) and re.fullmatch(r"[0-9a-f]{64}",k) for k in event["keys"])):
                    raise ValueError
                found.update(event["keys"])
    except (ValueError, OSError) as exc:
        raise ValueError("suppression.jsonl keys are unreadable. Reconcile the register before review.") from exc
    return found


def suppressed(row):
    path = _path()
    return bool(path.exists() and keys(row) & _known(path))


def register(row):
    """Record a refusal, idempotently. Never clear an earlier entry."""
    identities = keys(row)
    if not identities:
        raise ValueError("prospect.json identity requires a studio, legal entity, domain or recipient_ref.")
    path = _path()
    path.parent.mkdir(parents=True,exist_ok=True)
    if identities <= _known(path):
        return False
    payload = json.dumps(dict(at=clock.now().isoformat(),keys=sorted(identities)))+"\n"
    fd = os.open(path,os.O_WRONLY|os.O_CREAT|os.O_APPEND|os.O_NOFOLLOW,0o600)
    try:
        if os.write(fd,payload.encode()) != len(payload):
            raise OSError("Incomplete suppression register entry.")
        os.fsync(fd)
    finally:
        os.close(fd)
    return True


def capture(folder):
    """Import explicit case vetoes even when a local file was edited outside the CLI."""
    from .eligibility import FLAGS
    folder = Path(folder)
    if (not re.fullmatch(r"org-[1-9]\d{0,8}",folder.name)
            or folder.parent.absolute()!=_root().absolute() or folder.is_symlink()
            or folder.parent.is_symlink() or folder.parent.parent.is_symlink()):
        return
    def record(name):
        path = folder/(name+".json")
        if path.is_symlink() or not path.is_file():
            return {}
        try:
            value = json.loads(path.read_text(encoding="utf-8-sig"))
            return value if isinstance(value,dict) else {}
        except (ValueError,OSError):
            return {}  # Missing or invalid case data is reported by the checkpoint.
    opportunity = record("opportunity")
    rows = [r for r in (record("prospect"), opportunity.get("prospect")) if isinstance(r,dict) and r]
    outcomes = [record("outcome"), opportunity.get("outcome")]
    if (any(row.get(k) is True for k in FLAGS for row in rows) or
            any(row.get("consent") is False for row in rows) or
            any(isinstance(o,dict) and o.get("reason") in ("opt_out","opted_out") for o in outcomes)):
        for row in rows:
            if keys(row):
                register(row)


def reconcile():
    """Recheck external edits before a case decision or a batch learning review."""
    root = _root()
    if root.is_dir() and not root.is_symlink() and not root.parent.is_symlink():
        for folder in root.glob("org-*"):
            if folder.is_dir():
                capture(folder)

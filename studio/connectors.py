"""Opt-in business research connectors. No email delivery or contact harvesting."""
from __future__ import annotations

import html
import json
import os
from pathlib import Path
import re
import unicodedata
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request

_MAX = 2_000_000
_LOGIN = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?"
_CLAY_FIELDS = {"studio", "person", "title", "subject", "body", "source_urls", "draft_id", "status"}


class _Direct(HTTPRedirectHandler):
    """Do not forward credentials, identities or draft text to a redirected host."""
    def redirect_request(self, *args):
        return None


def _env(name, optional=False):
    value = os.environ.get(name, "").strip()
    if not value and optional:
        return ""
    if not re.fullmatch(r"[!-~]{1,2048}", value):
        raise ValueError(f"Set a valid {name} in the environment")
    return value


def _http(url, headers, body=None, *, ack=False, method=None):
    try:
        request = Request(url, data=body, headers={"User-Agent": "StudioScout/2", **headers}, method=method)
        with build_opener(_Direct()).open(request, timeout=12) as response:
            if not 200 <= response.status < 300:
                raise ValueError
            raw = response.read(_MAX+1)
            if len(raw) > _MAX:
                raise ValueError
            if ack and not raw.strip():
                return {}
            return json.loads(raw)
    except HTTPError as exc:
        exc.close()
        raise ValueError(f"Provider returned HTTP {exc.code}. Check settings and quota.") from None
    except Exception:
        raise ValueError("Provider unavailable or invalid response. Review the request before retrying.") from None


def _clean(s):
    return " ".join(unicodedata.normalize("NFC", s).split()) if isinstance(s, str) else ""


def _url(value):
    if not isinstance(value, str) or len(value) > 1500 or re.search(r"[\x00-\x20\\]", value):
        return False
    try:
        u = urlsplit(value)
        return bool(u.scheme == "https" and u.hostname and u.username is None
                    and not u.query and u.port in (None,443))
    except ValueError:
        return False


def _snippet(s):
    # Only public professional context. Skip signatures, contact data and file bodies.
    s = _clean(s)
    if not s or re.search(r"@|https?://|\b(?:token|secret|password|credential)\b", s, re.I):
        return ""
    return s[:500]


def github_commits(repo: str, author: str, limit: int = 10, *, authorized: bool = False) -> list[dict]:
    """Collect commit subjects for authorized, opted-in collaboration only. Never for cold outreach."""
    if authorized is not True:
        raise ValueError("GitHub evidence requires documented opt-in for this use. Exclude it from cold outreach.")
    if not re.fullmatch(_LOGIN + r"/[A-Za-z0-9_.-]{1,100}", repo) or repo.split("/")[1] in (".",".."):
        raise ValueError("Expected owner/repository")
    if not re.fullmatch(_LOGIN, author) or type(limit) is not int or not 1 <= limit <= 30:
        raise ValueError("Expected a GitHub login and limit 1–30")
    head = {"Accept":"application/vnd.github+json", "X-GitHub-Api-Version":"2026-03-10"}
    token = _env("GITHUB_TOKEN", optional=True)
    if token:
        head["Authorization"] = "Bearer " + token
    url = "https://api.github.com/repos/" + repo
    meta = _http(url, head)
    if (not isinstance(meta, dict) or meta.get("private") is not False
            or meta.get("visibility", "public") != "public" or _clean(meta.get("full_name")).casefold()!=repo.casefold()):
        raise ValueError("A matching public repository is required")
    rows = _http(url + "/commits?" + urlencode({"author":author, "per_page":limit}), head)
    if not isinstance(rows, list):
        raise ValueError("Unexpected GitHub data")
    out, seen = [], set()
    for x in rows[:limit]:
        if not isinstance(x, dict) or not isinstance(x.get("author"), dict):
            continue
        login = _clean(x["author"].get("login"))
        sha = _clean(x.get("sha"))
        if (login.casefold() != author.casefold() or sha in seen
                or not re.fullmatch("[0-9a-f]{40}", sha) or not isinstance(x.get("commit"), dict)):
            continue
        msg = x["commit"].get("message")
        text = _snippet(msg.splitlines()[0]) if isinstance(msg, str) and msg else ""
        if text:
            out.append({"id":"gh-"+sha, "text":text, "author":login,
                        "url":f"https://github.com/{repo}/commit/{sha}"})
            seen.add(sha)
    return out


def _turns(raw, ext):
    if ext == ".json":
        try:
            segments = json.loads(raw)
            if isinstance(segments,dict):
                segments = segments["segments"]
            if not isinstance(segments,list):
                raise ValueError
        except (ValueError, KeyError, RecursionError):
            raise ValueError("Expected a list of transcript segments") from None
        for item in segments:
            if isinstance(item,dict):
                yield item.get("speaker"), item.get("body", item.get("text"))
        return
    for line in raw.splitlines():
        line=line.strip()
        if not line or "-->" in line:
            continue
        # An unlabeled continuation never inherits the previous speaker.
        line = re.sub(r"^\[\d{1,2}:\d{2}(?::\d{2})?\]\s*", "", line)
        for part in re.split(r"(?=<v(?:\.[^\s>]+)?\s)", line, flags=re.I):
            m = re.match(r"^<v(?:\.[^\s>]+)?\s+([^>]{1,120})>(.+)$",part,re.I)
            if not m:
                m=re.match(r"^([^:<>{}]{1,120}):\s+(.+)$",part)
            if m:
                name, text = m.groups()
                text = re.split("</v>", text, flags=re.I)[0]
                yield html.unescape(name), html.unescape(re.sub(r"<[^>]{1,120}>", "",text))


def read_transcript(path: str, speaker: str, source_url: str) -> list[dict]:
    """Parse a permitted local transcript. Match explicit speaker labels only."""
    if not _clean(speaker) or not _url(source_url):
        raise ValueError("Provide a named speaker and a clean HTTPS citation without query parameters")
    f = Path(path)
    if f.suffix.lower() not in (".txt", ".vtt", ".srt", ".json") or not f.is_file():
        raise ValueError("Use a local TXT, VTT, SRT or JSON transcript")
    try:
        with f.open("rb") as stream:
            raw = stream.read(_MAX+1)
        if len(raw)>_MAX:
            raise ValueError
        decoded = raw.decode("utf-8-sig")
    except (OSError, ValueError):
        raise ValueError("Use a readable UTF-8 transcript up to 2 MB") from None
    out = []
    for i,(name,body) in enumerate(_turns(decoded, f.suffix.lower()),1):
        if _clean(name).casefold()!=_clean(speaker).casefold():
            continue
        text = _snippet(body)
        if text:
            out.append({"id":f"pod-{i}", "text":text, "author":_clean(speaker), "url":source_url})
        if len(out) == 200:
            break
    return out


def apollo_match(name: str, domain: str) -> dict:
    """One metered Apollo request. Only return a corroborated business role."""
    domain = _clean(domain).lower()
    name = _clean(name)
    if (len(domain)>253 or domain.startswith("www.") or
            not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}",domain)
            or not re.fullmatch(r"[\w. ’'-]{2,120}",name)):
        raise ValueError("Provide a full professional name and bare company domain")
    params = urlencode(dict(name=name, domain=domain, reveal_personal_emails="false", reveal_phone_number="false"))
    result = _http("https://api.apollo.io/api/v1/people/match?"+params,
                   {"X-Api-Key":_env("APOLLO_API_KEY"),"Accept":"application/json","Content-Type":"application/json"}, b"{}")
    person = result.get("person") if isinstance(result,dict) else None
    org = person.get("organization") if isinstance(person,dict) else None
    if (not isinstance(org,dict) or _clean(org.get("primary_domain")).casefold()!=domain
            or _clean(person.get("name")).casefold()!=name.casefold()
            or person.get("match_confidence", result.get("match_confidence"))!="high"
            or not _snippet(person.get("title"))):
        raise ValueError("Unconfirmed Apollo identity or title. Review manually.")
    return {"name":name,"domain":domain,"title":_snippet(person["title"])[:150]}


def clay_push(payload: dict) -> dict:
    """One explicit review-only write. The target table must have no outbound automation."""
    if (not isinstance(payload,dict) or set(payload)!=_CLAY_FIELDS or payload.get("status")!="review_only"
            or not all(isinstance(payload[k],str) and 0<len(payload[k].strip())<=5000 for k in _CLAY_FIELDS-{"source_urls"})
            or not re.fullmatch(r"[A-Za-z0-9._:-]{1,250}", payload["draft_id"])
            or not isinstance(payload["source_urls"],list) or not 1<=len(payload["source_urls"])<=20
            or not all(_url(u) for u in payload["source_urls"])):
        raise ValueError("Invalid review-only Clay record or source URLs")
    url = _env("CLAY_WEBHOOK_URL")
    if not re.fullmatch(r"https://api\.clay\.com/v3/sources/webhook/[A-Za-z0-9_-]{5,200}/?",url):
        raise ValueError("Expected a Clay HTTPS v3 source webhook URL")
    head = {"Content-Type":"application/json","x-clay-webhook-auth":_env("CLAY_WEBHOOK_TOKEN"),
            "x-clay-webhook-idempotency-key":payload["draft_id"]}
    result = _http(url, head, json.dumps(payload).encode(), ack=True)
    if not isinstance(result,dict) or result.get("success") is False or result.get("error"):
        raise ValueError("No valid acknowledgement from Clay. Check the table manually.")
    return {"status":"webhook_acknowledged","draft_id":payload["draft_id"]}

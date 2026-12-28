"""Render the sales wiki locally. Only an approved operator preview may replace its dedicated block."""
import hashlib
import json
from uuid import UUID

from . import connectors

MARKER = "Studio Scout | Call coach"
VERSION = "2025-09-03"


def wiki(report):
    def companies(n):
        return f"{n} company" if n == 1 else f"{n} companies"

    lines = ["Synthetic rehearsal · fictional calls only" if report["namespace"] == "simulation"
             else "Internal coaching · reviewed outcomes and proposed responses",
             "Ranked by distinct companies. A cleared objection does not establish a sale or license."]
    for motion, group in report["motions"].items():
        title = "Growth calls" if motion == "growth" else "Publisher licensing"
        lines.extend(["", f"{title.upper()}  /  {companies(group['companies'])}"])
        cards = [c for c in group["cards"] if c["topic"] != "other"]
        if not cards:
            lines.append("No classified objections in this snapshot.")
        unavailable = len(group["cards"]) - len(cards)
        if unavailable:
            lines.append("Unclassified concerns require local review.")
        for i, card in enumerate(cards, 1):
            outcomes = card["outcomes"]
            lines.extend([
                "", f"{i}. {card['title']}  ·  {companies(card['companies'])}",
                f"{outcomes['cleared']} cleared  /  {outcomes['blocked']} blocked  /  "
                f"{outcomes['pending']} pending  /  {card['unreviewed']} unreviewed",
                card["decision"],
            ])
            first = card["preferred"]
            for strategy in (first, "show" if first == "ask" else "ask"):
                lines.append(strategy.capitalize() + "  ·  " + card[strategy])
            if card["draft"]:
                lines.append("AI practice question  ·  " + card["draft"])
            lines.append("Next call  ·  " + card["drill"])
            lines.append("Boundary  ·  " + card["avoid"])
    return "\n".join(lines)


def _digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def managed(body):
    return MARKER + " | " + _digest(body)[:16] + "\n" + body


def target(page, block):
    page, block = str(UUID(page)), str(UUID(block))
    if page == block or not UUID(page).int or not UUID(block).int:
        raise ValueError("Specify a page and a distinct, dedicated paragraph block.")
    return page, block


def approval(page, block, body):
    return _digest("\n".join((*target(page, block), managed(body))))


def _read_block(data, page, block):
    parent = data.get("parent", {})
    if (data.get("object") != "block" or data.get("type") != "paragraph"
            or data.get("id") != block or parent.get("type") != "page_id" or parent.get("page_id") != page
            or data.get("archived") is not False or data.get("in_trash") is not False
            or data.get("has_children") is not False):
        raise ValueError("Notion destination must be the designated active, childless page paragraph.")
    content = []
    for item in data["paragraph"]["rich_text"]:
        annotations = item.get("annotations", {})
        if (item.get("type") != "text" or item["text"].get("link") or item.get("href")
                or any(v not in (False, "default") for v in annotations.values())):
            raise ValueError("Stop for a human review of the edited wiki block.")
        content.append(item["text"]["content"])
    return "".join(content)


def publish(report, *, live, page, block, approved):
    if live is not True or report["namespace"] != "operator":
        raise ValueError("Notion writes require an explicitly authorized operator run.")
    page, block = target(page, block)
    body = wiki(report)
    if approved != approval(page, block, body):
        raise ValueError("Review the local preview and authorize its exact content and destination.")
    headers = {"Authorization": "Bearer " + connectors._env("NOTION_TOKEN"),
               "Notion-Version": VERSION, "Content-Type": "application/json"}
    url = "https://api.notion.com/v1/blocks/" + block
    previous = _read_block(connectors._http(url, headers), page, block)
    desired = managed(body)
    if previous == desired:
        return "unchanged"
    if previous != MARKER and previous != managed(previous.partition("\n")[2]):
        raise ValueError("Unexpected Notion content or human edit. Reconcile it before refreshing.")
    # Keep each text run comfortably below the rich-text limit, including non-BMP characters.
    runs = [{"type": "text", "text": {"content": desired[i:i+950]}} for i in range(0, len(desired), 950)]
    if len(runs) > 100:
        raise ValueError("Wiki preview exceeds one block.")
    payload = json.dumps({"paragraph": {"rich_text": runs}}).encode()
    try:
        result = connectors._http(url, headers, payload, method="PATCH")
        if _read_block(result, page, block) != desired:
            raise ValueError
    except (AttributeError, KeyError, TypeError, ValueError):
        raise ValueError("Notion write unverified. Check the block before retrying. No automatic retry.") from None
    return "updated"

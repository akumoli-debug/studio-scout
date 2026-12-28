"""Translate a recurring business objection into one bounded, review-only question."""
VERSION = "approach-1"
ASK = {
    "proof": "Could a resolved bug show one input and its expected frame?",
    "budget": "Could you estimate preparation and licensing separately?",
    "adoption": "Which input format could reproduce one visual check?",
    "timing": "Would a scope check without files fit your schedule?",
    "isolation": "Could a file list identify one routine and its matching art?",
    "authority": "Who can review the code and art separately?",
    "scope": "Which uses would your team need to exclude?",
    "security": "Which metadata, if any, could your team discuss?",
}
# The buyer's concern selects the task. A publisher's own concern can narrow the first ask.
LIMITED = {
    "proof": "Could a bug ticket identify the input and expected frame without files?",
    "adoption": "Could an inventory list the replay format without sharing files?",
    "budget": "Could you estimate preparation separately without transferring files?",
}


def question(context):
    if not context.focus:
        return None
    if context.obstacle in ("security", "isolation", "timing") and context.focus in LIMITED:
        return LIMITED[context.focus]
    return ASK[context.focus]

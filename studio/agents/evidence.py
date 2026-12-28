"""Select only among source pairs already approved by the existing provenance checks."""
import re
from .. import ledger, learning

VERSION = "evidence-1"
WORDS = {
    "proof": {"replay", "trace", "defect", "regression", "frame", "bug"},
    "adoption": {"input", "format", "trace", "harness", "schema"},
    "budget": {"license", "licensing", "catalog", "estimate"},
    "timing": {"module", "sample", "prototype"},
    "isolation": {"sprite", "routine", "module", "asset"},
    "authority": {"publisher", "developer", "license"},
    "scope": {"evaluation", "license", "pilot"},
    "security": {"inventory", "metadata", "manifest"},
}


def choose(supported, weights, topic=None, action=None):
    if action is not None:
        from . import choices, signals
        options = [(learning.predict(weights, pair["x"]), signals.pair_fit(pair, topic)) for pair in supported]
        return supported[choices.select(options, action)]
    def value(pair):
        base = learning.predict(weights, pair["x"])
        if not topic:
            return base
        # Only the quoted first sentences count, and the detail must appear in both.
        a, b = (ledger.terms(re.split(r"(?<=[.!?])\s+", pair[side]["text"])[0]) for side in ("left", "right"))
        return .65 * base + .35 * bool(WORDS[topic] & a & b)
    return max(supported, key=value)

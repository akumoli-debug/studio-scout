"""Text-only tasks shared by offline rehearsals and authorized human review."""
from dataclasses import asdict, dataclass
from itertools import combinations


@dataclass(frozen=True)
class Instruction:
    label: str
    question: str
    action: str
    stop: str


TASKS={
    "scope":Instruction("Acceptance example",
        "Which observable result would make this example useful, and what similar result should fail?",
        "Before scope, the buyer writes one pass and one near miss on invented inputs. Use the same test for either example from the same revision.",
        "Pause if the test changes required scope, needs seller files or lacks a buyer owner."),
    "quote":Instruction("Itemized quote",
        "Which retrieval tasks are included, what would trigger extra work, and what is the maximum total?",
        "After scope, map retrieval, license fee, payment triggers and maximum exposure onto one worksheet before requesting a single quote. Keep the fee unchanged.",
        "Pause for missing approval, an uncapped item, a change of use or any amount above the reviewed limit."),
    "buyer":Instruction("Buyer decision packet",
        "What single issue would still block a purchase if the quote fits the agreed scope?",
        "Before the decision, use the buyer's own stated concern. Attach one relevant evidence reference and name a decision owner. Preserve all reviews.",
        "Stop after a refusal. Leave unknown concerns unclassified. Never treat rights or budget holds as persuasion opportunities."),
}
NEEDS={
    "proof":Instruction("Unclear evaluation value",
        "Which existing evaluation would miss this failure?",
        "Have the evaluation owner describe the failing baseline and measurable difference on an invented input.",
        "Hold if the buyer cannot identify an incremental use or measurable output."),
    "adoption":Instruction("Integration burden",
        "Which version, environment and invocation must reproduce the result?",
        "Have the integration owner check a blank manifest and fixture against the approved environment. Record gaps and an effort ceiling.",
        "Hold if a forbidden dependency, repository access or a rebuild is required."),
    "authority":Instruction("Unclear documentation",
        "Which item or intended use is missing a named approver or evidence reference?",
        "Index existing independently reviewed evidence by component, entity, recipient, use and exclusions. Refer gaps to rights review.",
        "An index cannot establish a right. Stop if any required grant, identity or permission is missing."),
    "budget":Instruction("Cost exposure",
        "Is the issue total commitment, payment timing or uncertainty about retrieval?",
        "Compare the quoted maximum and payment dates with the approved ceiling and budget period. Record the remaining exposure if delivery fails.",
        "Stop for a real cap breach, unapproved funds or an open-ended obligation. No autonomous counteroffer."),
}
FULL="_".join(TASKS)
ARMS=("control",)+tuple("_".join(keys) for n in range(1,len(TASKS)+1) for keys in combinations(TASKS,n))


def instructions(arm,need=None):
    """No model input, automatic approval, money amount or simulated outcome."""
    if arm not in ARMS:
        raise ValueError("Unknown buyer review assignment.")
    steps=arm.split("_")
    rows=[asdict(task) for k,task in TASKS.items() if k in steps]
    if "buyer" in steps and need in NEEDS:
        rows.append(asdict(NEEDS[need]))
    return rows

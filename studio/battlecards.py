"""Fixed boundaries and two candidate responses per call objection."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Card:
    title: str
    meaning: str
    pattern: str
    ask: str
    show: str
    drill: str
    avoid: str


CARDS = {
    "proof": Card(
        "What will this test catch?",
        "doubt about added value, benchmark results, proof of quality or ROI",
        r"\b(?:proof|prove|benchmark|value|evidence|roi|quality|better|metric|benefit)\b",
        "Which failure would your current benchmark miss? Let’s make that the pass condition.",
        "In the fictional ferry test, a one-line fix passes one of three checks. The corrected bow passes all three. Would that distinction change a decision?",
        "Ask for one failure mode, then run the docking test against it.",
        "Never present the ferry result as model performance or customer evidence."),
    "budget": Card(
        "The cost is unclear",
        "price, affordability, budget or financial approval",
        r"\b(?:price|pricing|costs?|expensive|budget|fees?|afford|pay)\b",
        "Which part is hardest to price, the work to prepare the files or the right to use them?",
        "We can sketch two separate lines for preparation and a limited license. Which one needs review first?",
        "Separate the two costs and identify who reviews the estimate.",
        "Do not name a rate, promise payment or imply a purchase."),
    "adoption": Card(
        "It won’t fit our workflow",
        "integration with an existing tool, data format or evaluation pipeline",
        r"\b(?:integrat\w*|workflow|schema|format|pipeline|tooling|harness|compatible)\b",
        "What’s the smallest input your existing evaluation harness can run?",
        "The mock task pairs one input trace with one expected frame. Which field would your harness need next?",
        "Map one input and one expected output before discussing scale.",
        "Avoid promising compatibility or access to any partner files."),
    "timing": Card(
        "There’s no time right now",
        "timing, conflicting priorities, lack of team capacity or staff",
        r"\b(?:busy|bandwidth|timing|capacity|priorit\w*|quarter|deadline|staff|time)\b",
        "Is the constraint a release deadline or the amount of work involved?",
        "The one-move brief fits on a page. Would a scope check alone help, or should we pause?",
        "Identify the constraint and accept a pause without scheduling an automatic follow-up.",
        "A request to stop always ends the conversation."),
    "authority": Card(
        "Who can authorize this?",
        "ownership, third-party art, chain of title, approval authority or decision maker",
        r"\b(?:own(?:er|ership)?|rights?|permission|sign.?off|third.party|contractor|approve|authority|decision.maker)\b",
        "Who controls the original art, and who can approve use of the matching routine?",
        "We can mark code, art and third-party material separately on a blank checklist. Which line needs a different reviewer?",
        "Map the rights holder for each component before requesting files.",
        "A publisher credit or a verbal yes cannot clear rights."),
    "scope": Card(
        "Where will the data go?",
        "AI training, evaluation limits, resale, retention or onward sharing",
        r"\b(?:train(?:ing)?|retention|resale|resell|redistribut\w*|shar(?:e|ing)|onward|ai use|reuse)\b",
        "Which uses must be excluded before your team can consider an evaluation?",
        "Our proposed scope is 90 days of internal evaluation only. Training and onward sharing are excluded. What else needs review?",
        "Restate the proposed purpose and ask what must be excluded.",
        "Any expanded use needs separate review. Never imply a license exists."),
    "isolation": Card(
        "Pulling one piece is too much work",
        "effort to extract, isolate or package code and matching visuals from the game build",
        r"\b(?:extract\w*|isolat\w*|separat\w*|untangl\w*|packag\w*|carve|dependencies|coupled|pull out)\b",
        "Could a closed bug ticket identify a replay, the matching sprite and one routine from the same build?",
        "The ferry brief pairs one move with one visual check. Could we start with a list of what exists, without any files?",
        "Start with a resolved defect. Ask for an inventory and a separate effort estimate.",
        "Do not request an entire repository or assume extraction is free."),
    "security": Card(
        "Source code cannot leave",
        "source code confidentiality, repository access or internal security policy",
        r"\b(?:secur\w*|confidential\w*|nda|leak\w*|repository|source code|private|repo)\b",
        "Which metadata, if any, could you discuss without exposing source code?",
        "The fictional example uses a file inventory first. Would an empty checklist be appropriate for your security reviewer?",
        "Keep files in place and ask whether a metadata review is permissible.",
        "Never request credentials, bypass controls or promise secure transfer."),
}
REVIEW = Card("Unclassified objection", "", "", "What would need to change for this to be useful?",
              "", "Check the original turn and decide whether a new topic is warranted.",
              "Leave this out of the sales wiki until reviewed.")

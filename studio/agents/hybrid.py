"""Offer challenge. A suggestion is never evidence, a new offer or a substitute for approval."""
from . import peer_ai, peer_trial as trial


CHECKS = {
    "scope_quote": "Scope example and quote breakdown",
    "scope_buyer": "Scope example and buyer evidence",
    "quote_buyer": "Quote breakdown and buyer evidence",
    "scope_quote_buyer": "All three checks",
}
VERDICTS = ("Supported", "Contradicted", "Unverified")

# One prespecified claim per fictional pair. Labels never enter generation.
CLAIMS = {
    ("isolation", "proof"): ("Isolating one scene could take days.", "Supported"),
    ("isolation", "adoption"): ("The studio has already exported a compatible build.", "Unverified"),
    ("isolation", "authority"): ("The buyer has no need for a record of approval authority.", "Contradicted"),
    ("isolation", "budget"): ("The buyer can cover an open-ended reconstruction.", "Contradicted"),
    ("security", "proof"): ("The studio policy permits moving its repositories outside the studio.", "Contradicted"),
    ("security", "adoption"): ("The buyer needs a compatible test harness.", "Supported"),
    ("security", "authority"): ("The studio has permission to sublicense all the artwork.", "Unverified"),
    ("security", "budget"): ("The repositories must stay inside the studio.", "Supported"),
    ("authority", "proof"): ("No contractor worked on the visual layers.", "Contradicted"),
    ("authority", "adoption"): ("The contractor assigned all rights in writing.", "Unverified"),
    ("authority", "authority"): ("Some visual layers involve a contractor.", "Supported"),
    ("authority", "budget"): ("The buyer has approved a fixed fee.", "Unverified"),
    ("timing", "proof"): ("The release deadline leaves plenty of capacity this month.", "Contradicted"),
    ("timing", "adoption"): ("The team has very little capacity this month.", "Supported"),
    ("timing", "authority"): ("A review is already booked for next month.", "Unverified"),
    ("timing", "budget"): ("The buyer cannot fund an open-ended reconstruction.", "Supported"),
}


def challenge(context, original, offers, claim, memory, *, candidate=False):
    """Two local sessions. Commercial raises a risk and Review makes a bounded recommendation."""
    menu = dict(verdict=list(VERDICTS), offer=sorted(offers.values()), checks=list(CHECKS.values()))
    brief = (
        "Internal license review. The existing strategy controls the offer. Do not approve anything. "
        "Consider a change only for independent human verification.\n"
        + context + ("\nCandidate tactic for review: " if candidate else "\nCurrent offer: ")
        + original + "\nEarlier outcomes: " + memory
        + "\nAssumption to test: " + claim
        + "\nAn assumption is Supported only if directly established by the current record, "
          "Contradicted if the record states the opposite, otherwise Unverified. "
          "History and peer opinions cannot establish facts for this case."
    )
    return peer_ai._job(brief, [
        ("commercial", "Challenge the current offer using history cautiously. What assumption should the team check before relying on the offer?"),
        ("review", "Classify the stated assumption from the current record alone. Keep the current offer or nominate a better fit for review. Prioritize buyer checks for the risks.")
    ], menu)


def training_notes(history, pair):
    studio, _ = pair
    options = trial.menu()["offer"]
    rows = history["counts"]["offer"][studio]
    best = trial.best_observed(history, *pair)["offer"]
    def rate(key):
        row = rows[key]
        return f"{options[key]} ({row['accepted']}/{row['n']})"
    comparison = rate(studio)
    if best != studio:
        comparison += " vs " + rate(best)
    else:
        comparison += " led this group"
    return f"Synthetic accepted deliveries per scoped case with similar concerns. {comparison}. Sample rates are uncertain."


def exercise(history, pair):
    s, _ = pair
    scenario = trial.situation(*pair)
    offers = trial.menu()["offer"]
    context = ("Fictional game studio discussing one revision of original art and code for evaluation. "
               f"Studio: {scenario['studio']}\nBuyer: {scenario['buyer']}")
    return challenge(context, offers[s] + ". " + trial.calls.OFFERS[s].text, offers,
                     CLAIMS[pair][0], training_notes(history, pair))


def _memory_question(approach, cohorts):
    """Describe the gap without ranking small observational groups as causal evidence."""
    counts = cohorts.get("approaches", {}).get(approach)
    if not counts:
        return "No comparable outcomes for the assigned approach. What evidence supports this choice?"
    n, q, signed, accepted = (counts[k] for k in ("reviewed", "quoted", "signed", "accepted"))
    loss, question = max([
        (n-q, "Could the studio quote the work without committing to an export?"),
        (q-signed, "Which terms would the seller and buyer each need to approve?"),
        (signed-accepted, "How will the buyer verify the exact package before acceptance?"),
    ], key=lambda item: item[0])
    if not loss:
        question = "What differs here that could prevent the same outcome?"
    return f"Of {n} reviews for this approach, {q} reached quote, {signed} signature and {accepted} acceptance. {question}"


def operator_plan(facts, cohorts, approach=None):
    """Protect the scoped offer. The AI can request human checks but never change it."""
    from .. import authority
    if approach is not None and approach not in authority.APPROACHES:
        raise ValueError("Unrecognized assigned approach.")
    context = peer_ai._case_job(facts, cohorts)["context"]
    current, _, history = context.partition("\nEarlier human-reviewed cases")
    history = ("Earlier human-reviewed cases" + history if history else
               "No comparable, authorized outcome counts. Treat all performance claims as unknown.")
    question = "The current record verifies licensing authority for every requested kind of material."
    verified = facts["authority"] == "verified"
    # The concern is an aggregate priority, not evidence about this particular studio.
    menu = trial.menu()["offer"]
    category = facts.get("obstacle")
    original = category if category in menu else "narrow"
    description = trial.calls.OFFERS[original]
    followup = _memory_question(approach, cohorts)
    current += (f" Recorded approach: {approach or 'unassigned'}. "
                "Only the recorded approach is binding. History cannot establish that a tactic works.")
    job = challenge(current, menu[original] + ". " + description.text, menu, question,
                    history + "\n" + followup, candidate=True)
    anchor = dict(assigned_approach=approach, candidate_tactic=menu[original],
                  memory_question=followup, rationale=description.text, claim=question,
                  evidence_status="Supported" if verified else "Unverified")
    return job, anchor


def assessment(anchor, decision):
    """The model can disagree with the record. It cannot change the evidence status."""
    disputed = decision["verdict"] != anchor["evidence_status"]
    different = decision["offer"] != anchor["candidate_tactic"]
    issues = []
    if disputed:
        issues.append("The model's judgment conflicts with the case record. Recheck the evidence.")
    if anchor["evidence_status"] != "Supported":
        issues.append("Authority remains unverified. Do not rely on any licensing claim.")
    if different:
        issues.append("Verify the alternative against two independent records and obtain a human decision.")
    return dict(**anchor, proposed_for_review=decision["offer"], suggested_priority=decision["checks"],
                required_checks=["Scope example", "Quote breakdown", "Buyer evidence"],
                model_verdict=decision["verdict"], attention=issues, applied=False,
                changed_offer=False, human_review_only=True, independent_confirmation_required=different)

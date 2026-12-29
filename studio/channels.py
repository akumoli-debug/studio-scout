"""Acquisition routes are distinct from where a lead was discovered."""
from . import deals, eligibility, offers, suppression
from .agents import approach, calls, choices, signals, targeting, paths

CHANNELS = {
    "direct": "Studio business route",
    "desk": "Licensing desk",
    "inbound": "Inbound seller request",
    "publisher": "Publisher or label",
    "fund": "Portfolio fund",
    "adviser": "Studio adviser",
    "port": "Porting partner",
    "qa": "QA partner",
    "tools": "Tooling partner",
    "association": "Developer association or event",
    "referral": "Supplier referral",
    "wind_down": "Rights holder after delisting",
    "workshop": "Opt-in technical workshop",
    "archive": "Archive office hours",
    "freelancer": "Freelance introduction",
}
PARTNERS = frozenset(("publisher", "fund", "adviser", "port", "qa", "tools",
                      "association", "referral", "freelancer"))
ORIGINS = ("steam", "epic", "direct", "code", "upgrade", "project", "store", "updates", "archive")
SIGNALS = ("now", "patch", "handoff", "rights_reversion", "sunset", "source_release",
           "postmortem", "migration", "catalog", "opt_in", "unshipped", "workflow")
# Discovery signals guide human checks. Only the confirmed counterparty can negotiate.
PLAYBOOK = {
    "direct": ("Business development", "Confirm the studio controls the proposed title and can discuss AI use."),
    "desk": ("Licensing lead", "Check the seller’s standard terms against the proposed scope and exclusions."),
    "inbound": ("Rights lead", "Match the original inquiry to the studio, title and decision maker."),
    "publisher": ("Publisher licensing lead", "Separate distribution rights from control of source, art and production history."),
    "fund": ("Portfolio operations", "Ask for a studio-approved introduction to its commercial lead. No portfolio data."),
    "adviser": ("Publishing adviser", "Check the mandate, fees and conflicts before a client-approved introduction."),
    "port": ("Release producer", "Separate porting contributions from the rights holder’s original build."),
    "qa": ("QA producer", "Check whether internal results still match the source revision. No client files."),
    "tools": ("Technical producer", "Check project history separately from tools and middleware licenses."),
    "association": ("Partnerships lead", "Use opt-in meeting permissions. Membership alone conveys no permission."),
    "referral": ("Studio partnerships", "Verify that the referred studio asked to be introduced."),
    "wind_down": ("Appointed rights holder", "Verify current authority over the delisted title. Never target former staff."),
    "workshop": ("QA lead", "Use a fictional example. Attendance requires separate follow-up permission."),
    "archive": ("Release archivist", "Check title custody, matching revisions and the owner’s exclusions."),
    "freelancer": ("Authorized producer", "Verify the referral agreement, both opt-ins and a genuine route gap."),
}

def _briefs(row, channels, coach, profile, assessment=None):
    """Share this row's analysis within one invocation. Build separate route records."""
    context = calls.extract(coach,simulated=False) if coach else calls.Context(None,None,False)
    topic = context.focus
    pages, excluded = signals.sources(row)
    points = deals.source([row],profile=profile)[0]["priority_score"]
    if assessment:
        points = assessment["score"]
    preview = targeting.expanded([dict(row,priority_score=points)],topic,"medium")[0] if topic else {}
    question = approach.question(context) or (
        "Which parts of the proposed scope could the rights holder consider, and what must be excluded?")
    practice = choices.rehearsal(topic,"ask") if topic else None
    routes = {}
    for channel in channels:
        role, task = PLAYBOOK[channel]
        routes[channel] = dict(
            targeting=dict(priority=points,role=role,coach_preview=preview.get("priority_score")),
            evidence=dict(pages=len(pages),excluded=dict(excluded),support=preview.get("evidence_support")),
            approach=dict(channel=channel,check=task,question=question),
            coach=dict(focus=topic,obstacle=context.obstacle,practice=practice),
            commercial="Compare seller terms, price, term and AI uses. Record a separate human decision.",
            technical="Check the exact signed schedule against local bytes. Never execute delivered content.",
            sending_enabled=False, automatic_activation=False, human_review_only=True)
        if assessment:
            paths.apply(routes[channel], channel, assessment, approach.question(context))
    return routes


def brief(row, channel, coach=None, profile=offers.STUDIO_SCOPE):
    """Internal agent handoff. No raw excerpts, recipients or suggested authority."""
    if channel not in CHANNELS:
        raise ValueError("channel requires a registered acquisition route.")
    assessment = paths.assess(row) if paths.annotated(row, profile) else None
    if assessment and (assessment["hold"] or offers.exclusion(row,profile) or row.get("bucket")=="excluded"):
        raise ValueError("Resolve the research hold first.")
    return _briefs(row,(channel,),coach,profile,assessment)[channel]


def plan(rows, profile, coach=None):
    """Compare routes for a whole queue. A lead is never permission to approach."""
    offers.load(profile)
    suppression.reconcile()
    entries=[]
    for i,row in enumerate(rows,1):
        if row.get("synthetic") or row.get("simulation") or row.get("namespace")=="simulation":
            raise ValueError("Use public research or operator leads, never training examples.")
        hold = ("suppressed" if eligibility.suppressed(row) else
                offers.exclusion(row,profile) or row.get("hold") or
                ("Excluded by intake." if row.get("bucket")=="excluded" else ""))
        if "urls" in row and "sources" not in row:
            row=dict(row,sources=[dict(url=url,label="Public study evidence") for url in row["urls"]])
        assessment = paths.assess(row) if not hold and paths.annotated(row,profile) else None
        if assessment:
            hold = assessment["hold"]
        routes = {} if hold else _briefs(row,CHANNELS,coach,profile,assessment)
        entries.append(dict(row=i,studio=row.get("studio"),title=row.get("game",row.get("title")),
                            hold=hold, channels=routes,approved_for_contact=False))
    return dict(offer=profile,rows=entries,channel_names=dict(CHANNELS),eligible=sum(not e["hold"] for e in entries),
                human_review_only=True,sending_enabled=False,automatic_activation=False,purchase_enabled=False)

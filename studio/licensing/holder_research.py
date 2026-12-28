"""Human verification hypotheses for the 30 frozen public studio records.

The first check is an analyst judgment. A method never implies that a desk,
introduction, seller request, mandate or license exists. No outcome labels,
simulation draws, personal contacts or raw page text enter this screen.
"""
from .__main__ import desk
from .agents import validate_url
from .. import eligibility


# Studio and title identify the original research question. The link fragments
# pick supporting pages from the saved evidence, independently of URL order.
# Held titles have only a reason and a prerequisite for reviewing the hold.
CHECKS = {
    ("SCS Software", "Euro Truck Simulator 2"): (
        "direct", ("map-qa", "/technology", "scs-blender-tools"),
        "Map QA and the studio’s toolchain are documented. Rights to particular map objects remain unknown.",
        "Identify the business entity for one map revision. Check its code and original prefab grants separately, excluding branded models."),
    ("Hinterland Studio", "The Long Dark"): (
        "direct", ("/about", "dev-diary-may-2023"),
        "Hinterland describes self-publishing and a production workflow.",
        "Check whether the original survival game’s contracting entity still controls its source and artwork. Separate later adaptations."),
    ("Motion Twin", "Dead Cells"): (
        None, ("motiontwin.com/faq", "motiontwin.com/en/"),
        "The studio reported eight people and outside contributions.",
        "Keep on hold until current staffing and the employing entity for the original production period are documented."),
    ("System Era Softworks", "Astroneer"): (
        "direct", ("seven-years", "astroneer-in-2026"),
        "The update discusses expansion tickets. A retrospective provides historical staffing context.",
        "Check whether the expansion and base game share a contracting entity for code and visual changes. Exclude community tickets."),
    ("Fatshark", "Warhammer Vermintide 2"): (
        "publisher", ("mod-tools", "available-on-xbox"),
        "The studio documents mod tools for a franchise title. Franchise permissions are unresolved.",
        "Map the franchise licensor and developer separately. Require a written boundary for original routines and art that excludes protected franchise material."),
    ("11 bit studios", "Frostpunk"): (
        "direct", ("Annual-Report", "reveal-of-frostpunk"),
        "The study records several teams and retirement of the original engine.",
        "Match the original release to its contracting entity and surviving revision. Separate game assets from engine rights and later editions."),
    ("Keen Software House", "Space Engineers"): (
        "desk", ("keenswh.com/contact", "full-source-code-access"),
        "An official contact page and historical source access are documented. Current licensing terms are unknown.",
        "Check whether a commercial licensing desk exists. Compare any current title-specific source terms with the separate art and AI evaluation permissions."),
    ("Shiro Games", "Northgard"): (
        "direct", ("more-about-us", "map-editor"),
        "The studio describes a team and a map editor that can support multiple sources of content.",
        "Check the studio’s authority over one shipped campaign map, the placement code and original tiles. Exclude player maps."),
    ("Abbey Games", "Reus 2"): (
        "partner", ("abbeygames.com/about", "freelance-2d-animator"),
        "An external animation listing raises a provenance question. It establishes no contract or referral.",
        "Only consider a studio-authorized production introduction with both parties’ opt-in. Verify assignments for animation layers independently of game code."),
    ("Introversion Software", "Prison Architect"): (
        None, ("https://introversion.co.uk/prisonarchitect/",),
        "The developer records a title sale to Paradox in 2018. Archive custody remains unresolved.",
        "Keep on hold. Trace the transfer schedule and any later assignments through current title records before identifying a potential grantor."),
    ("Crate Entertainment", "Grim Dawn"): (
        "direct", ("crateentertainment.com/about", "Guide.pdf#page=2"),
        "The modding guide describes an editor and core project data.",
        "Identify an original terrain revision. Verify who may license the source and matching texture separately from public editor access."),
    ("Team Cherry", "Hollow Knight"): (
        "inbound", ("teamcherry.com.au/about", "hk-done-quick"),
        "Historical accounts describe a small development team. Present contributor coverage is uncertain.",
        "Wait for a voluntary studio nomination. Recheck current staffing, the original title entity and contributor assignments for each sprite layer."),
    ("Re-Logic", "Terraria"): (
        "direct", ("re-logic.com/team", "journeys-end"),
        "The record documents texture pack support and a studio team.",
        "Check the contracting entity against a shipped revision’s original texture inventory and rendering code. Exclude community packs."),
    ("Lo-Fi Games", "Kenshi"): (
        "direct", ("kenshi-2-news", "modders-pack"),
        "The staffing reference concerns a sequel. An earlier pack describes character assets.",
        "Identify which entity controls the first game’s character rig and source revision. Keep sequel and modder materials separate."),
    ("Ludeon Studios", "RimWorld"): (
        "direct", ("waylith-engine", "update-1-7-is-out"),
        "The studio describes an engine migration and performance comparisons.",
        "Check whether one entity can grant access to the pre-migration drawing code and paired original textures. Separate engine and mod dependencies."),
    ("Rebellion", "Sniper Elite 5"): (
        None, ("rebellion.com/about-us", "sniper-elite-5"),
        "The group reports over 500 people across several lines of business.",
        "Keep on hold until the employing production unit and its current staffing can be checked independently of group totals."),
    ("Hello Games", "No Man’s Sky"): (
        "direct", ("anniversary", "build-engineer"),
        "Studio material describes ongoing development, multi-platform builds and artist tools.",
        "Check the title entity’s authority over a specific desktop build and associated art. Exclude platform kits and third-party tools."),
    ("Ninja Kiwi", "Bloons TD 6"): (
        "publisher", ("mtg.com/playamp", "Capital-Markets-Day"),
        "The parent describes multiple sites. Build and support custody by office is unresolved.",
        "Compare parent and operating-company mandates for this title. Verify which entity can license source and visuals and which approvals must be joint."),
    ("TaleWorlds Entertainment", "Mount & Blade II Bannerlord"): (
        "direct", ("Bannerlord/Blog", "News/399"),
        "The engine team describes graphics work and a version-matched toolkit.",
        "Identify the business owner for a matching game and tool version. Check rights to game code and original art separately from toolkit redistribution."),
    ("Facepunch Studios", "Rust"): (
        "desk", ("facepunch.com/publishing", "10-years-of-rust"),
        "The studio has a publishing page and a documented Rust production history.",
        "Check whether publishing handles outbound licensing of Rust itself. Verify authority for its game code and visuals before considering any playtest metadata."),
    ("Subset Games", "Into the Breach"): (
        "partner", ("subsetgames.com/contact", "itb_ae"),
        "The study identifies multiple specialists and a later edition with additional content.",
        "If a production partner volunteers an introduction, check both opt-ins and the mandate. Separate original code and art from later contributions."),
    ("ConcernedApe", "Stardew Valley"): (
        "inbound", ("stardewvalley.net/faq", "programmer_needed"),
        "The study distinguishes solo development from later team contributions.",
        "Wait for a voluntary rights-holder nomination identifying the entity and release. Compare initial authorship with later contributor assignments."),
    ("Free Lives", "Broforce"): (
        "publisher", ("broforce-press-kit", "freelives.net/about"),
        "The press kit identifies an outside publisher, a level editor and Unity.",
        "Compare publisher and developer mandates for shipped campaign levels, scripts and art. Exclude user levels and engine components."),
    ("Spiderweb Software", "Geneforge 2 Infestation"): (
        "inbound", ("come_aboard", "geneforge2/"),
        "Studio material describes a small operation and a way for outside artists to contribute.",
        "Wait for a voluntary nomination covering the remake. Recheck staffing and separate retained rights to original and contributed artwork."),
    ("Weather Factory", "Book of Hours"): (
        None, ("book-of-hours-streamer", "book-of-years"),
        "The record describes a two-person studio and expansion work.",
        "Keep on hold. Verify current staffing for this studio before reviewing any expansion scope."),
    ("Kitfox Games", "Boyfriend Dungeon"): (
        "publisher", ("kitfoxgames.com/en/about",),
        "Kitfox develops and publishes titles. This project is described as in-house.",
        "Match this title to its development entity and contracting authority. Exclude other developers’ projects in the publishing portfolio."),
    ("Positech Games", "Democracy 4"): (
        None, ("positech.co.uk/about", "democracy4/faq"),
        "The business is described as a one-person operation with external art dependencies.",
        "Keep on hold. Verify current staffing before assessing the separate art and simulation-engine boundaries."),
    ("Nerial", "Reigns"): (
        "publisher", ("Devolver-Digital-Annual-Report", "nerial.co.uk"),
        "A group filing covers the franchise. The original title’s chain of control after acquisition is unclear.",
        "Check the original title against acquisition schedules. Identify any parent consent reserved for source or art licensing, excluding later franchise entries."),
    ("Suspicious Developments", "Tactical Breach Wizards"): (
        "direct", ("category/making-games", "pitch-tactical"),
        "A public development account describes the transition from a prototype to a small studio.",
        "Trace the original prototype to the entity behind the shipped revision. Check assignments for any retained code and design assets."),
    ("The Behemoth", "Castle Crashers"): (
        "direct", ("remastered", "painter-boss-paradise"),
        "The studio describes a remaster and later alternate player and weapon art.",
        "Match each candidate visual layer to a release and its controlling entity. Check the paired game routine separately from remaster and expansion content."),
}


def screen():
    """Return inert, cited verification tasks. Keep local and frozen vetoes outside routing."""
    as_of, rows = desk()
    identities = {(r["studio"], r["title"]) for r in rows}
    if as_of != "2026-12-26" or len(rows) != len(CHECKS) or identities != set(CHECKS):
        raise ValueError("Recheck holder hypotheses against the changed study frame.")
    result = []
    for row in sorted(rows, key=lambda r: r["id"]):
        studio, title = row["studio"], row["title"]
        method, references, why, step = CHECKS[studio, title]
        urls = []
        for fragment in references:
            matches = [url for url in row["urls"] if fragment in url]
            if len(matches) != 1:
                raise ValueError(f"Recheck the supporting page for study id {row['id']}.")
            validate_url(matches[0])
            urls.append(matches[0])
        hold = row["hold"]
        if eligibility.suppressed(row) or hold == "Hold for suppression.":
            hold = "Hold for suppression."
            step = "Stop all approaches. Retain the existing veto."
        elif hold and method:
            step = "Resolve the existing hold before any route review."
        elif not hold and method is None:
            raise ValueError("Review the released hold before assigning a verification method.")
        result.append(dict(id=row["id"], as_of=as_of, studio=studio, title=title,
                           method=None if hold else method, hold=hold, why=why, next_step=step, urls=urls,
                           namespace="public_research", access_verified=False, rights_verified=False,
                           approved_for_contact=False, sending_enabled=False, purchase_enabled=False,
                           clearance_granted=False, automatic_activation=False, human_review_only=True))
    return result

"""Internal hypotheses about timing. No named profile is used to score responses."""
from . import agents
from .__main__ import desk
from .speed_agents import plan


# Source indices refer to the frozen study's URLs for background only. These are
# proposed future checkpoints. A document, job post or old release is no trigger.
# A title absent from this list never receives a proposed route or a package.
WINDOWS = {
    "Rust": (
        "patch", 2,
        "Watch for the first maintenance build after a replay format change.",
        "Check dated build notes for playback compatibility. A producer must confirm a local test with matching inputs and no player records.",
        "An opt-in release retrospective with the internal playtest lead."),
    "Euro Truck Simulator 2": (
        "patch", 0,
        "Watch for a map team closing a round of road placement corrections.",
        "Match a dated map fix to its release branch. Verify that an original junction and a passing route test exist without brands.",
        "A map QA lead could invite the licensing owner to a patch review."),
    "Frostpunk": (
        "migration", 1,
        "Look for a milestone when the team can retire a comparison build of the original engine.",
        "Require a current milestone and confirmation that the old build still runs independently. Engine retirement alone is insufficient.",
        "An opt-in legacy build review led by the original title producer."),
    "Grim Dawn": (
        "migration", 2,
        "Look for the last supported export from a retiring editor version.",
        "Check the editor version history and verify a studio-authored export can load without distributing the editor.",
        "An opt-in handover from the tools lead to the producer who owns the release."),
    "Space Engineers": (
        "migration", 3,
        "Check for a physics revision that closes support for a prior block format.",
        "Verify a dated compatibility change and retained collision test. Earlier source availability confers no permission for this use.",
        "An engine producer could sponsor a voluntary licensing discussion."),
    "Northgard": (
        "patch", 1,
        "Look for a campaign map update after the last editor compatibility fix.",
        "Match the dated update to a first-party tile and a saved placement result. Exclude player-created maps.",
        "An opt-in campaign review hosted by the map editor producer."),
    "Warhammer Vermintide 2": (
        "handoff", 2,
        "Watch for a platform release completing animation checks across builds.",
        "Confirm platform sign-off and whether a neutral rig survives outside the franchise license. Stop if rights are unclear.",
        "A platform producer could arrange a two-sided opt-in introduction to licensing."),
    "Kenshi": (
        "migration", 2,
        "Look for a maintenance handover of the original character tools during sequel work.",
        "Verify the original rig version, title-specific team and retained clothing test. A sequel announcement cannot establish custody.",
        "A voluntary introduction from the original rigging lead to the studio producer."),
    "RimWorld": (
        "migration", 1,
        "Watch for the point when side-by-side comparisons with an older engine end.",
        "Verify both version numbers and confirm that a paired internal reference scene still runs without mods.",
        "An opt-in review led by the migration producer and the release owner."),
    "Terraria": (
        "patch", 2,
        "Watch for a maintenance release closing texture alignment issues.",
        "Confirm a dated tile rendering change and verify the reference sheet is studio work with all replacement packs disabled.",
        "A studio art lead could request an opt-in commercial review of one tile set."),
    "Mount & Blade II Bannerlord": (
        "migration", 2,
        "Watch for a game update that replaces a matching authoring kit version.",
        "Check the tool and game version pair. Verify the older mesh test can run without redistributing the kit.",
        "An opt-in compatibility review with the tools producer and a rights lead."),
    "Astroneer": (
        "patch", 1,
        "Look for a producer closing the last group of terrain fixes after an expansion.",
        "Verify release notes and a studio-run reproduction on that build. Exclude support conversations and customer worlds.",
        "An opt-in discussion at expansion close led by the production owner."),
    "Reigns": (
        "catalog", 0,
        "Look for a parent catalog review that treats the original release separately from licensed variants.",
        "Verify a current review of the first title, which entity holds its records and who can approve this particular AI use.",
        "An opt-in introduction from the parent catalog manager to the original title owner."),
    "Bloons TD 6": (
        "handoff", 0,
        "Watch for a desktop and mobile version reaching feature parity after a port update.",
        "Confirm both version dates and identify the office controlling the desktop test without mobile platform materials.",
        "An opt-in handover between platform production and the desktop release lead."),
    "Castle Crashers": (
        "handoff", 0,
        "Look for sign-off on refreshed animation assets for a remastered edition.",
        "Verify a dated art handoff and confirm the matched original frames are studio-authored, outside any workshop submissions.",
        "An opt-in referral from the remaster art producer to the licensing owner."),
    "Stardew Valley": (
        "patch", 0,
        "Look for the close of a desktop patch cycle after a seasonal art update.",
        "Separate the team release period from solo development. Verify the tile change and test belong to the desktop branch.",
        "A voluntary release review with the first-party production lead."),
    "No Man’s Sky": (
        "handoff", 1,
        "Watch for platform sign-off after a graphics pipeline update.",
        "Verify matching release revisions and a desktop material reference free of platform tools. A hiring notice cannot establish timing.",
        "A build engineering lead could facilitate an opt-in introduction to the platform producer."),
    "The Long Dark": (
        "catalog", 0,
        "Look for a catalog review of an older survival release before a new edition.",
        "Verify the production archive for that release remains separate from adaptation agreements and external publishing work.",
        "A voluntary back-catalog discussion chaired by the self-publishing lead."),
    "Hollow Knight": (
        "catalog", 0,
        "Look for an original-title rights review ahead of a catalog reissue.",
        "Recheck current team size and the author of each sprite layer. Require independent confirmation of the review date.",
        "An opt-in licensing discussion led by the studio business owner."),
    "Broforce": (
        "catalog", 0,
        "Look for a publisher reviewing which campaign materials can be reused in a new edition.",
        "Verify a current title review and confirm which entity controls the shipped obstacle code and artwork. Exclude user levels.",
        "A two-sided opt-in introduction between the publisher’s rights lead and the original producer."),
    "Into the Breach": (
        "handoff", 1,
        "Watch for acceptance of a new platform edition while desktop comparison tests are still available.",
        "Verify sign-off and separate the desktop grid routine from any partner modifications before scoping.",
        "An opt-in referral from the port coordinator to the original release producer."),
    "Tactical Breach Wizards": (
        "patch", 1,
        "Watch for a post-release update fixing the way targeting is shown.",
        "Verify a dated release fix, a matching shipped test and independent custody of the assets. Exclude prototype dependencies.",
        "A voluntary retrospective led by the designer responsible for release validation."),
    "Reus 2": (
        "catalog", 1,
        "Look for a rights reconciliation when an animation contract closes.",
        "Verify a title-specific review date and identify one fully internal sequence. A freelance listing cannot establish a contract.",
        "A studio production lead could invite the rights reviewer to an opt-in discussion."),
    "Boyfriend Dungeon": (
        "catalog", 0,
        "Look for an internal review of studio-developed titles before the next publishing slate.",
        "Confirm this title is in the review and that its UI history is separate from publishing client records.",
        "A voluntary introduction through the in-house producer responsible for the title."),
    "Geneforge 2 Infestation": (
        "handoff", 1,
        "Watch for final art acceptance on a remake maintenance build.",
        "Verify the remake revision, staffing and ownership of the new icon. Exclude legacy or commissioned material with uncertain rights.",
        "An opt-in discussion with the remake producer following art sign-off."),
}


def cards(rows):
    """Attach internal rehearsal notes only to the frozen public identities.

    Preserve added vetoes. A modified input cannot remove a prior hold, replace
    an evidence link, supply contact details or inject instructions into a card.
    """
    agents.indexed(rows, 30)
    original = agents.indexed(desk()[1], 30)
    result = []
    for row in rows:
        base = original[row["id"]]
        if any(row.get(k) != base[k] for k in ("studio", "title", "domain", "urls")):
            raise ValueError("Recheck the frozen studio identity, title and context sources.")
        proposed = plan(row)
        card = plan(base)
        signal, index, trigger, verification, route = WINDOWS.get(base["title"], ("", 0, "", "", ""))
        if proposed["hold"] or card["hold"] or not signal:
            card.update(hold=card["hold"] or "Hold for eligibility or permission review.",
                        package="", exclude="", check="")
            signal = trigger = verification = route = ""
        card.update(signal=signal, trigger=trigger, verification=verification, route=route,
                    source=base["urls"][index], context=base["note"], timing_verified=False)
        result.append(card)
    return result

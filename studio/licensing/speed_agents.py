"""Buyer-side preparation for an offline one-release licensing rehearsal."""
from dataclasses import dataclass

from .growth_calls import profile
from .growth_market import Path, legal_days


OFFER = ("A fixed fee to license one existing scene from a shipped build, with matching source code, "
         "studio-owned artwork and an existing test record. The buyer brings a budget range, "
         "exclusions and a pass criterion. No new development. One named recipient, 90 days "
         "of internal AI evaluation only. No player data, training or onward sharing.")
QUESTION = ("If the fee works, could your team license the code and art for this one scene "
            "as it stands, or would another rights holder need to approve it?")
# Hypotheses tied to the named title, never evidence that a file or a right exists.
# No names, material or questions enter the simulated market.
IDEAS = {
    "Rust": ("A local replay sample and prop", "Player sessions and server records",
             "Repeat the same movement on two runs. Compare the final prop position."),
    "Euro Truck Simulator 2": ("A generic junction from a closed map patch", "Logos, vehicle models and third-party map data",
                              "Place the same curb on a fixed route and check its distance from the lane."),
    "Frostpunk": ("One building placement scene from an earlier release", "Engine internals and later editions",
                  "Place one structure twice and compare its footprint with the grid."),
    "Grim Dawn": ("A prop placement example from an editor export", "Editor distribution and external assets",
                  "Load the exported scene and confirm the prop count and placement."),
    "Space Engineers": ("One collision scene with an original block", "Engine distribution and community creations",
                        "Replay contact and check the gap between the surfaces."),
    "Northgard": ("A campaign tile and its placement routine", "Community maps and expansion packs",
                  "Load a fixed start state and compare the tile and collision boundaries."),
    "Warhammer Vermintide 2": ("An internal animation transition on a neutral rig", "Franchise assets and mods",
                               "Step through the transition and check for discontinuity at the join."),
    "Kenshi": ("An original rig and one garment animation", "Sequel and mod content",
               "Replay a fixed pose and check the garment boundary."),
    "RimWorld": ("One internal scene from a migration test", "Engine code and mods",
                 "Load the same arrangement and compare projected positions with a reference."),
    "Terraria": ("One tile sheet and drawing routine", "Replacement texture packs",
                 "Render adjacent tiles at two zoom levels and test for a seam."),
    "Mount & Blade II Bannerlord": ("A mesh and its import routine from one patch", "Authoring tools and external meshes",
                                   "Compare the imported mesh bounds with the saved reference."),
    "Astroneer": ("One internally tested terrain placement", "Community reports and player worlds",
                  "Place an object at the test coordinates and check its height."),
    "Reigns": ("A card layout from the first game", "Licensed spin-offs and shared parent systems",
               "Replay a swipe and compare the final card bounds."),
    "Bloons TD 6": ("One desktop tower placement scene", "Mobile kits and account records",
                    "Check a tower placement against its footprint at two scales."),
    "Castle Crashers": ("An official sprite refresh and animation routine", "Workshop submissions",
                        "Compare the weapon anchor with a reference frame."),
    "Stardew Valley": ("One seasonal tile and its selection logic", "Partner ports and unverified contributions",
                       "Run the same day transition and check the tile selected."),
    "No Man’s Sky": ("A material test from one desktop build", "Platform SDKs and player discoveries",
                     "Render a fixed light setup and check the material against a reference."),
    "The Long Dark": ("A snow surface scene and blending routine", "Adaptation and external publishing work",
                      "Compare a fixed lighting transition against a known result."),
    "Hollow Knight": ("A single internal sprite movement case", "Commissioned layers and music",
                      "Replay the motion and check sprite alignment at the turn."),
    "Broforce": ("One shipped campaign obstacle", "User levels and publisher-controlled material",
                 "Trigger the obstacle and compare the resulting terrain mask."),
    "Into the Breach": ("An original desktop grid selection case", "Porting partner and platform work",
                       "Select a cell and verify the highlight position at two resolutions."),
    "Tactical Breach Wizards": ("An aiming indicator from the shipped game", "Prototype dependencies",
                                "Replay a target choice and compare indicator and affected cells."),
    "Reus 2": ("A terrain animation and its playback code", "Commissioned artwork",
               "Play one transition and verify the frame sequence."),
    "Boyfriend Dungeon": ("An in-house menu layout from the shipped version", "Publishing clients and outside art",
                          "Switch menu state and verify the selection bounds."),
    "Geneforge 2 Infestation": ("An icon and scaling code from the remake", "Original game and commissioned art",
                                "Render at two scales and compare against reference dimensions."),
}

# Review assignments are advisory. No clock, reviewer or agent authorizes contact.
REVIEWS = (
    ("Before approach", "Buyer lead", "Confirm a named licensee, AI use, fee range and authority to propose it. Missing budget stops the proposal."),
    ("Before approach", "Partnerships", "Verify title, entity, permitted route, consent, suppression and explicit human approval. An intermediary receives no materials."),
    ("At interest", "Commercial analyst", "Prepare the price and scope comparison while the studio considers fit. Keep the seller quote separate."),
    ("At interest", "Contract coordinator", "Prepare recipient, exclusions and open issues for counsel. If seller terms exist, flag deviations. No clearance."),
    ("At interest", "Technical reviewer", "Define one test using a synthetic fixture. No code, files or repository access."),
    ("After quote", "Human reviewers", "Recheck exact terms, rights, security, recipient and approvals. No access before a separate signed agreement."),
    ("After delivery", "Independent reviewer", "Verify the manifest and reproduce the test. Require an independent human final decision."),
)


def plan(row):
    """Scope agent and technical agent supply an internal hypothesis or a firm hold."""
    card = dict(studio=row["studio"], title=row["title"], hold="", package="", exclude="", check="",
                namespace="simulation", synthetic=True, sending_enabled=False, approved_for_contact=False,
                buyer_confirmed=False, budget_approved=False, rights_verified=False)
    if profile(row) is None:
        card["hold"] = row["hold"] or "Resolve eligibility before preparing a scope."
    elif row["title"] not in IDEAS:
        card["hold"] = "No reviewed rehearsal for this title."
    else:
        card["package"], card["exclude"], card["check"] = IDEAS[row["title"]]
    return card


@dataclass(frozen=True)
class Work:
    """Maximum calendar days of removable serial preparation. No approval time credit."""
    pricing: int = 0
    paperwork: int = 0
    rework: int = 0
    after_scope: bool = False

    def __post_init__(self):
        if any(type(v) is not int or v < 0 for v in (self.pricing,self.paperwork,self.rework)):
            raise ValueError("Use nonnegative whole days.")
        if type(self.after_scope) is not bool or (self.after_scope and self.pricing):
            raise ValueError("Pricing cannot start early when preparation waits for scope.")


PARALLEL = Work(4, 10)


def reschedule(case, path, work):
    """Move only internal preparation. Transitions, vetoes and external waits stay fixed.

    The pricing worksheet starts at interest while scope is checked. Another person
    prepares contract inputs from that same point. The latter window ends at the
    rescheduled quote, so pricing gains cannot be counted twice.
    """
    days = path.days
    if len(days) < 2:
        return path
    call, scope = days[:2]
    # Price preparation is part of the base 2–11 days, never the studio's extra work.
    price = min(work.pricing, scope-call, int(case.draws[9]*10))
    if len(days) == 2:  # No qualified quote. The outcome is learned earlier.
        return Path(days, path.end-price, path.reason)
    quote = days[2]-price
    contract = 0
    if len(days) >= 4 or path.reason == "rights_or_recipient_hold":
        # Keep the core 14-day minimum and every long/exception review day.
        start = scope if work.after_scope else call
        contract = min(work.paperwork, quote-start, legal_days(case.draws[13])-14)
        contract -= work.rework
    saved = price + contract
    return Path((call, scope, quote) + tuple(d-saved for d in days[3:]),
                path.end-saved, path.reason)

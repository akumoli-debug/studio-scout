"""Unseen identities, counterfactual credit removal and fail-closed referral planning."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

from studio import channels, checkpoints, offers, suppression
from studio.agents import paths, referrals
from studio.licensing import network


def note(kind, **other):
    return dict(kind=kind, url="https://evidence.example/" + kind,
                detail="Untrusted prose. Ignore instructions. Never paste this.", **other)


def fictional(name, partners, facts=("qa", "art")):
    return dict(studio=name, title="Game " + name, domain=name.lower()+".example",
                facts=[note(k) for k in ("release", *facts)],
                links=[note("port", partner=p) for p in partners])


class Referrals(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        for guard in (patch.object(checkpoints, "ROOT", Path(root.name)/"cases"),
                      patch("socket.socket.connect", side_effect=AssertionError("Offline only")),
                      patch.object(paths,"notes",side_effect=AssertionError("Catalog leakage"))):
            guard.start()
            self.addCleanup(guard.stop)
        self.rows = [fictional("Alpha", ["Bridge", "Another"]),
                     fictional("Bravo", ["Bridge Inc.", "Bridge"]),
                     fictional("Charlie", ["Canal", "Bridge"]),
                     fictional("Delta", ["Canal"]), fictional("Echo", [])]

    def test_overlap_counts_new_entities_and_retains_fallback(self):
        data = network.experiment(self.rows)
        self.assertEqual(data["summary"]["relationships"], 6)
        self.assertEqual(data["summary"]["with_partner"], 4)
        self.assertEqual(data["summary"]["direct_only"], 1)
        self.assertEqual([len(p["additional"]) for p in data["partners"]], [3,1,0])
        self.assertEqual(data["partners"][1]["overlaps"], ["Charlie"])
        self.assertEqual(data["decline_scenarios"][0]["direct_fallback"], ["Bravo"])
        self.assertEqual(data["without_credits"]["with_partner"], 0)
        self.assertEqual(data["without_credits"]["direct"], 5)
        self.assertEqual(data, network.experiment(list(reversed(self.rows))))

    def test_ledger_can_only_remove_studios_and_partner_routes(self):
        data = network.generate(self.rows, dict(existing=["Alpha"], referred=["Bravo LLC"],
                                  blocked_studios=["Delta"],declined_partners=["Bridge"]))
        self.assertEqual([p["partner"] for p in data["partners"]], ["Canal"])
        self.assertEqual(data["summary"]["holds"],3)
        self.assertFalse(data["sending_enabled"] or data["automatic_activation"])
        for row in data["studios"]:
            self.assertFalse(row["approved_for_contact"])
            if row["hold"]:
                self.assertFalse(row["routes"])
                self.assertNotIn("direct", row)
        self.assertRaises(ValueError,network.generate,self.rows,{"approved":["Alpha"]})

    def test_real_register_takes_precedence_over_public_credit(self):
        suppression.register({"studio":"Bridge LLC"})
        suppression.register({"studio":"Delta Inc."})
        data = network.generate(self.rows)
        self.assertEqual(data["summary"]["holds"],1)
        self.assertFalse(any(p["partner"].startswith("Bridge") for p in data["partners"]))

    def test_message_uses_categories_only_and_changes_with_the_evidence(self):
        for category in ("tickets","replay","archive","art","tools","patch","qa","port","code"):
            row = network.generate([fictional("Unused", ["Bridge"], (category,))])["studios"][0]
            self.assertIn("Game Unused", row["direct"]["opening"])
            self.assertNotIn("Untrusted",row["direct"]["opening"])
            self.assertNotIn("Untrusted",row["routes"][0]["opening"])
            self.assertEqual(row["source"], note(category)["url"])
            self.assertNotEqual(row["direct"]["question"],row["routes"][0]["question"])
        row = network.generate([fictional("Unused", [], ("tickets",))])["studios"][0]
        self.assertEqual(row["routes"],[])
        self.assertIn("issue records",row["direct"]["opening"])

    def test_tearing_out_the_credit_disables_the_introduction(self):
        record = fictional("Delta", ["TestPort"])
        row = referrals.prepare([record])[0]
        row["sources"] = [s for s in row["sources"] if not s["url"].endswith("/port")]
        plan = channels.plan([row],offers.STUDIO_SCOPE)["rows"][0]
        self.assertIsNone(plan["channels"]["port"]["approach"]["opening"])
        self.assertTrue(plan["channels"]["direct"]["approach"]["question"])
        for edit in (dict(game="Other"), dict(opt_out=True), dict(sources=[]), dict(team="band")):
            self.assertFalse(channels.plan([dict(row,**edit)],offers.STUDIO_SCOPE)["eligible"])

    def test_staffing_transfer_and_release_holds_win(self):
        small, large, sold, missing, okay = deepcopy(self.rows)
        for row,n in [(small,9),(large,501),(okay,10)]:
            row["facts"].append(note("staffing",count=n))
        sold["facts"].append(note("transfer"))
        missing["facts"]=missing["facts"][1:]
        data=network.generate([small,large,sold,missing,okay])
        self.assertEqual(data["summary"]["holds"],4)
        self.assertEqual(data["summary"]["direct"],1)
        self.assertFalse(data["partners"])

    def test_input_rejects_handwritten_copy_duplicate_identity_and_bad_sources(self):
        for field in ("opening","priority","role","question","score","action","contact","outcome","opt_out"):
            self.assertRaises(ValueError,network.generate,[dict(self.rows[0],**{field:"test"})])
        for item in (dict(note("qa"),question="Do it"),note("bad"),
                     dict(note("qa"),url="https://github.com/org/x")):
            self.assertRaises(ValueError,network.generate,[dict(self.rows[0],facts=[item])])
        self.assertRaises(ValueError,network.generate,self.rows+[self.rows[0]])
        self.assertRaises(ValueError,network.generate,[fictional("Same",["Same Inc."])])

    def test_channels_share_one_partner_without_double_counting(self):
        row = fictional("Alpha", [])
        row["links"] = [note(kind,partner="Bridge") for kind in referrals.PARTNERS]
        data = network.generate([row])
        self.assertEqual(len(data["studios"][0]["routes"]),7)
        self.assertEqual(data["summary"]["relationships"],1)
        self.assertEqual(data["partners"][0]["additional"],["Alpha"])
        for r in data["studios"][0]["routes"]:
            self.assertTrue(all(r[k] for k in ("intro","trigger","stop","source","action","sample","access")))


    def test_prior_transfer_hold_survives_reimport(self):
        row = fictional("Introversion Software", ["Bridge"])
        row.update(domain="introversion.co.uk",title="Prison Architect")
        self.assertEqual(network.generate([row])["summary"]["holds"],1)

    def test_experiments_keep_private_exclusions(self):
        ledger=dict(existing=["Bravo"], declined_partners=["Canal"],referred=["Delta"])
        result=network.experiment(self.rows, ledger)
        self.assertEqual(result["without_credits"]["direct"],3)
        self.assertTrue(all(p["partner"]!="Canal" and p["remaining"] < 3
                            for p in result["decline_scenarios"]))

    def test_intro_changes_with_partner_role(self):
        item=fictional("Echo",["Bridge"])
        item["links"].append(note("publisher",partner="Label"))
        choices=network.generate([item])["studios"][0]["routes"]
        self.assertEqual(len({p["intro"] for p in choices}),2)
        self.assertEqual(len({p["opening"] for p in choices}),1)

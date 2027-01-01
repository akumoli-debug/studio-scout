"""Only invented records in isolated temporary operator roots."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from studio import cases, checkpoints as gates, clock, review
from studio.agents import operator_memory as memory
if __package__:
    from . import test_authority as auth, test_case_routes as routes, test_flow_cli as fixture
else:
    import test_authority as auth, test_case_routes as routes, test_flow_cli as fixture


day = fixture.day
EMPTY = {k: {} for k in memory.DIMENSIONS}
OFFER = "code-and-art-v1"


class OperatorMemory(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.snapshot = self.root / "operator_memory.json"
        for guard in (patch.object(gates, "ROOT", self.root / "cases"),
                      patch("socket.socket.connect", side_effect=AssertionError("offline only"))):
            guard.start()
            self.addCleanup(guard.stop)
        when = clock.at(day(20))
        when.__enter__()
        self.addCleanup(when.__exit__, None, None, None)

    def approve(self, group, stage, reviewer):
        preview = gates.checkpoint(group, stage=stage)
        self.assertEqual(preview["status"], "pending")
        gates.checkpoint(group, stage=stage, decision="approve", reviewer=f"reviewer-{reviewer}",
                         confirm=preview["fingerprint"])

    def case(self, number, reason=None, *, feedback=90, profile="code-and-art-v1"):
        name = ("Tide", "Pine", "Dune", "Rock", "Ash", "Grove")[number-1]
        group = f"org-{number}"
        domain = name.lower() + ".example.org"
        page = "https://" + domain + "/business"
        prospect = dict(fixture.reviewed_candidate(), studio=name + " Fixture", domain=domain,
                        legal_entity=name + " Fixture Ltd", contact=page, source_contact=page,
                        recipient_ref=f"route-{number}", sources=[dict(label="Business contact page", url=page)])
        if feedback:
            prospect["feedback_until"] = day(feedback)
        brief = dict(request_ref="request-3", recipient="Fictional Lab", use="evaluation",
                     access="recipient_only", duration_days=180)
        brief[next(k for k in cases.BUYER if k.endswith("_role"))] = "direct_licensee"
        path = gates.ROOT / group / "opportunity.json"
        with clock.at(day(0)):
            cases.new(group, [prospect], 1, method="desk", channel="desk",
                      profile=profile, brief=brief, coach=routes.coach())
            record = cases.read(path)
            record["route"]["permission_ref"] = "permission-3"
            review.write(path, record)
            cases.sync(group)
            if not reason:
                return path
            self.approve(group, "outreach", 1)
        with clock.at(day(8)):
            record["terms"].update(contacted_on=day(0), manual_contact_ref="contact-3", replied_on=day(3))
            if reason != "declined":
                record["terms"].update(qualified_quote_on=day(8), commercial_ref="scope-3", quote_ref="quote-3",
                                       entity_ref="entity-3", amount_minor=10000, currency="USD",
                                       pricing_model="fixed", exclusivity="non_exclusive")
            review.write(path, record)
            cases.sync(group)
            cases.attach(group, authority=auth.proof(record))
            self.approve(group, "terms", 2)
        record = cases.read(path)
        record["outcome"].update(observed_on=day(19), reason=reason, outcome_ref="decision-3")
        signed = reason in ("accepted", "build")
        if signed:
            package = self.root / name
            record["schedule"] = fixture.imported_schedule(brief, package, profile=profile)
            record["schedule"].update(studio=prospect["studio"], legal_entity=prospect["legal_entity"])
            record["outcome"].update(signed_on=day(12), legal_ref="legal-3", technical_ref="technical-3",
                                     accepted_on=day(19) if reason == "accepted" else None)
        review.write(path, record)
        cases.sync(group)
        if signed:
            gates.verify_package(group, package, "reviewer-3")
        self.approve(group, "final", 4)
        return path

    def cohort(self):
        self.case(1, "accepted", feedback=30)
        self.case(2, "build")
        self.case(3, "declined")
        return self.case(4)

    def test_counts_are_reviewed_and_private_and_recall_never_writes(self):
        self.cohort()
        self.assertEqual(memory.recall("org-4"), EMPTY)
        counts = dict(reviewed=3, quoted=2, signed=2, accepted=1)
        expected = dict(EMPTY, channels={"desk": counts}, topics={"budget": counts}, approaches={"standard": counts})
        saved = {OFFER: dict(expected, pricing={"fixed":dict(reviewed=2, quoted=2, signed=2, accepted=1)})}
        self.assertEqual(memory.rebuild(), saved)
        self.assertEqual(cases.read(self.snapshot), dict(namespace="operator", version=1, offers=saved))

        def files():
            return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        before = files()
        self.assertEqual(memory.recall("org-4"), expected)
        self.assertEqual(memory.recall("org-1"), EMPTY)  # only two other eligible cases
        self.assertEqual(files(), before)

    def test_stale_package_expiry_and_revoke_remove_credit_without_rebuild(self):
        self.cohort()
        memory.rebuild()
        with clock.at(day(31)):
            self.assertEqual(memory.recall("org-4"), EMPTY)
        file = self.root / "Tide" / "code.fixture"
        original = file.read_bytes()
        file.write_bytes(b"other inert content")
        self.assertEqual(memory.recall("org-4"), EMPTY)
        file.write_bytes(original)
        self.assertTrue(memory.recall("org-4")["channels"])
        last = gates._latest(gates._history(gates.ROOT / "org-1"), "final")
        gates.checkpoint("org-1", stage="final", reviewer="reviewer-4", decision="revoke",
                         confirm=last["fingerprint"])
        self.assertEqual(memory.recall("org-4"), EMPTY)
        self.assertEqual(memory.rebuild()[OFFER]["channels"]["desk"]["accepted"], 0)

    def test_no_lookup_after_withdrawal_or_for_ambiguous_targets(self):
        path = self.cohort()
        memory.rebuild()
        original = cases.read(path)
        for change in (dict(identity_ambiguous=True), dict(studio_aliases=["Tide Fixture"]),
                       dict(feedback_until=day(19))):
            review.write(path, dict(original, prospect=dict(original["prospect"], **change)))
            cases.sync("org-4")
            self.assertEqual(memory.recall("org-4"), EMPTY)
        review.write(path, original)
        cases.sync("org-4")
        self.assertTrue(memory.recall("org-4")["topics"])
        cases.opt_out("org-1")
        self.assertEqual(memory.recall("org-4"), EMPTY)
        self.assertEqual(memory.rebuild()[OFFER]["channels"]["desk"]["reviewed"], 2)

    def test_missing_permission_cross_offer_and_tampered_snapshot(self):
        self.cohort()
        self.case(5, "price", feedback=None)
        self.case(6, profile="art-only-v1")
        self.assertEqual(memory.rebuild()[OFFER]["channels"]["desk"]["reviewed"], 3)
        self.assertEqual(memory.recall("org-6"), EMPTY)
        data = cases.read(self.snapshot)
        data["offers"][OFFER]["channels"]["desk"]["accepted"] = True
        review.write(self.snapshot, data)
        self.assertEqual(memory.recall("org-4"), EMPTY)
        self.assertEqual(memory.recall("../org-4"), EMPTY)

    def test_unsafe_snapshot_and_directory_do_not_redirect_writes(self):
        destination = self.root / "untouched"
        destination.write_text("before")
        self.snapshot.symlink_to(destination)
        self.assertEqual(memory.recall("org-1"), EMPTY)
        with self.assertRaises(ValueError):
            memory.rebuild()
        self.assertEqual(destination.read_text(), "before")
        alias = self.root / "alias"
        alias.symlink_to(self.root, target_is_directory=True)
        with patch.object(gates, "ROOT", alias / "cases"), self.assertRaises(ValueError):
            memory.rebuild()

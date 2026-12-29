"""Exercise the 30-day Clockwork Port pilot with disposable records and inert files."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from studio import cases, channels, checkpoints as gates, clock, deals, offers, pipeline, review
from studio.licensing import scope

if __package__:
    from . import test_authority as authority, test_flow_cli as fixture
else:
    import test_authority as authority, test_flow_cli as fixture


day = fixture.day
GROUP = "org-3"
PILOT = offers.PILOT


def register(confirmed=False):
    data = fixture.imported_scope(confirmed)
    data["campaign"] = PILOT
    record = data["records"][0]
    record["fit"].update(owns_chat=False, owns_drives=None)
    if confirmed:
        record["coverage"].update(start="2024-01-01", end=day(0), internal_issues=310, linked_build_code_qa=96)
    return data


class PaidPilot(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for guard in (patch.object(gates, "ROOT", self.root/"cases"),
                      patch("socket.socket.connect", side_effect=AssertionError("Offline only")),
                      patch("studio.connectors._http", side_effect=AssertionError("Offline only"))):
            guard.start()
            self.addCleanup(guard.stop)
        self.file = gates.ROOT/GROUP/"opportunity.json"
        self.delivery = self.root/"delivery"
        self.buyer = dict(request_ref="request-3", recipient="Fictional Lab", buyer_role="direct_licensee",
                          use="evaluation", access="recipient_only", duration_days=30)

    def approve(self, stage, reviewer):
        pending = gates.checkpoint(GROUP, stage=stage)
        self.assertEqual((pending["stage"], pending["status"]), (stage, "pending"))
        self.assertFalse(pending["sending_enabled"] or pending["purchase_enabled"] or pending["clearance_granted"])
        result = gates.checkpoint(GROUP, stage=stage, decision="approve", reviewer=reviewer, minutes=4,
                                  confirm=pending["fingerprint"])
        self.assertEqual(result["status"], "approve")

    def start(self, channel="qa"):
        row = dict(fixture.reviewed_candidate(), feedback_until=day(365))
        if channel == "qa":
            row.update(published_business_route=False, contact=None, source_contact=None, sources=[])
        with clock.at(day(0)):
            queue = pipeline.scout([row], profile=PILOT)
            self.assertIn("profile_fit_ref", queue[0]["missing"])
            self.assertFalse(channels.plan(queue, PILOT)["rows"][0]["approved_for_contact"])
            cases.new(GROUP, queue, 1, channel=channel, method="partner" if channel=="qa" else "desk",
                      approach="narrow", brief=self.buyer, studio_register=register())
            record = cases.read(self.file)
            record["route"]["permission_ref"] = "permission-3"
            if channel == "qa":
                record["route"].update(invitation_ref="invite-3", mandate_ref="mandate-3",
                                       fee_conflict_ref="conflict-3", partner_opt_in=False)
                review.write(self.file, record)
                with self.assertRaisesRegex(ValueError, "partner_opt_in"):
                    cases.sync(GROUP)
                    gates.checkpoint(GROUP, stage="outreach")
                record["route"]["partner_opt_in"] = True
            review.write(self.file, record)
            cases.sync(GROUP)
            self.approve("outreach", "reviewer-1")
            body = cases.read(self.file.parent/"preview.json")["body"]
            self.assertIn("redacted tickets", body)
            self.assertIn("30 days", body)
            self.assertNotIn("artwork", body)

    def quote(self, channel="qa"):
        self.start(channel)
        with clock.at(day(4)):
            record = cases.read(self.file)
            record["terms"].update(contacted_on=day(1), manual_contact_ref="manual-3", replied_on=day(3))
            review.write(self.file, record)
            cases.sync(GROUP)
            cases.attach(GROUP, authority=authority.proof(record))
        with clock.at(day(10)):
            cases.attach(GROUP, studio_register=register(True))
            record = cases.read(self.file)
            record["terms"].update(qualified_quote_on=day(9), quote_ref="quote-3", entity_ref="entity-3",
                                   amount_minor=99999, currency="USD", pricing_model="fixed",
                                   exclusivity="non_exclusive", pilot_fixes=40)
            review.write(self.file, record)
            cases.sync(GROUP)

    def schedule(self):
        manifest = fixture.imported_schedule(self.buyer, self.delivery, PILOT)
        manifest.update(offer=PILOT, agreement_expires=day(43),
                        pilot_review=dict(linked_fixes=40, studio_owned=True, attachment_free=True,
                                          single_snapshot=True, review_ref="qa-3", quote_ref="quote-3"))
        return manifest

    def signed(self, channel="qa"):
        self.quote(channel)
        with clock.at(day(10)):
            self.approve("terms", "reviewer-2")
        with clock.at(day(14)):
            row = cases.read(self.file)
            row["schedule"] = self.schedule()
            row["outcome"].update(signed_on=day(14), observed_on=day(14), reason="open",
                                  legal_ref="legal-3", outcome_ref="decision-3")
            review.write(self.file, row)
            cases.sync(GROUP)
            self.assertEqual(gates.checkpoint(GROUP, stage="final")["status"], "pending")
            self.assertFalse(gates.observation(GROUP)["credited"])
        with clock.at(day(30)):
            row["outcome"].update(observed_on=day(30), accepted_on=day(30), reason="accepted",
                                  technical_ref="technical-3")
            review.write(self.file, row)
            cases.sync(GROUP)

    def test_qa_referral_to_accepted_delivery_then_file_change_and_opt_out(self):
        self.signed()
        with clock.at(day(30)):
            self.assertRaises(ValueError, gates.checkpoint, GROUP, stage="final")
            self.assertRaises(ValueError, gates.verify_package, GROUP, self.delivery, "reviewer-2")
            extra = self.delivery/"attachment.fixture"
            extra.write_text("unlisted fixture", encoding="utf-8")
            self.assertRaises(ValueError, gates.verify_package, GROUP, self.delivery, "reviewer-3")
            extra.unlink()
            self.assertEqual(gates.verify_package(GROUP, self.delivery, "reviewer-3")["status"], "hashed")
            self.assertRaises(ValueError, self.approve, "final", "reviewer-3")
            self.assertFalse(gates.observation(GROUP)["credited"])
            self.approve("final", "reviewer-4")
            self.assertTrue(gates.observation(GROUP)["credited"])
        with clock.at(day(180)):
            self.assertTrue(gates.observation(GROUP)["credited"])
            (self.delivery/"tickets.fixture").write_text("edited", encoding="utf-8")
            self.assertFalse(gates.observation(GROUP)["credited"])
            cases.opt_out(GROUP)
            self.assertTrue(gates.observation(GROUP)["suppressed"])

    def test_licensing_desk_can_complete_the_same_narrow_pilot(self):
        self.signed("desk")
        with clock.at(day(30)):
            gates.verify_package(GROUP, self.delivery, "reviewer-3")
            self.approve("final", "reviewer-4")
            self.assertTrue(gates.observation(GROUP)["credited"])
            cases.opt_out(GROUP)
            self.assertFalse(gates.observation(GROUP)["credited"])

    def test_evaluation_only_and_only_for_the_original_buyer(self):
        self.assertEqual(offers.load()["id"], offers.LEGACY)
        self.assertTrue(deals.buyer_scope_valid(self.buyer, "evaluation", profile=PILOT))
        for extra in (dict(duration_days=29), dict(duration_days=31), dict(access="downstream"),
                      dict(buyer_role="referral_only"), dict(use="training")):
            altered = dict(self.buyer, **extra)
            self.assertFalse(deals.buyer_scope_valid(altered, altered["use"], profile=PILOT))
        with clock.at(day(30)):
            report = register(True)
            self.assertRaises(ValueError, scope.review, report, strict=True)
            self.assertEqual(scope.review(report, strict=True, campaign=PILOT)["campaign"], PILOT)
            for flag in ("owns_code", "owns_tickets", "stable_team", "shipped_revenue_title"):
                conflict = deepcopy(report)
                conflict["records"][0]["fit"][flag] = False
                self.assertRaises(ValueError, scope.review, conflict, strict=True, campaign=PILOT)
            report["records"][0]["coverage"]["linked_build_code_qa"] = 0
            self.assertRaises(ValueError, scope.review, report, strict=True, campaign=PILOT)

    def test_approval_cannot_exceed_scope_or_hide_missing_rights(self):
        self.quote()
        with clock.at(day(10)):
            record = cases.read(self.file)
            for key, value in (("pilot_fixes", 97), ("pilot_fixes", True), ("pilot_fixes", 0),
                               ("amount_minor", 0), ("pricing_model", "subscription")):
                altered = deepcopy(record)
                altered["terms"][key] = value
                review.write(self.file, altered)
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    cases.sync(GROUP)
                    gates.checkpoint(GROUP, stage="terms")
            del record["authority"]["rights"]["tickets"]
            review.write(self.file, record)
            self.assertRaises(ValueError, cases.sync, GROUP)

    def test_signed_schedule_must_match_approved_snapshot(self):
        self.signed()
        with clock.at(day(30)):
            record = cases.read(self.file)
            for key, value in (("linked_fixes", 41), ("studio_owned", False), ("single_snapshot", False),
                               ("attachment_free", False), ("review_ref", None), ("quote_ref", "quote-8")):
                altered = deepcopy(record)
                altered["schedule"]["pilot_review"][key] = value
                review.write(self.file, altered)
                cases.sync(GROUP)
                with self.subTest(key=key), self.assertRaises(ValueError):
                    gates.verify_package(GROUP, self.delivery, "reviewer-3")

    def test_signed_dates_and_reviews_cannot_override_the_approved_term(self):
        self.signed()
        with clock.at(day(30)):
            record = cases.read(self.file)
            for date in (day(42), day(44)):
                altered = deepcopy(record)
                altered["schedule"]["agreement_expires"] = date
                review.write(self.file, altered)
                cases.sync(GROUP)
                with self.assertRaisesRegex(ValueError, "30-day term"):
                    gates.verify_package(GROUP, self.delivery, "reviewer-3")
            record["outcome"]["technical_ref"] = record["outcome"]["legal_ref"]
            review.write(self.file, record)
            cases.sync(GROUP)
            with self.assertRaisesRegex(ValueError, "separate reviews"):
                gates.verify_package(GROUP, self.delivery, "reviewer-3")

    def test_extra_material_missing_permissions_and_redaction_are_blocked(self):
        with clock.at(day(30)):
            row = dict(fixture.reviewed_candidate(), profile_fit_ref="review-3", offer=PILOT, buyer_scope=self.buyer)
            manifest = self.schedule()
            def rights(m):
                return deals.rights(row, m, profile=PILOT)["status"]
            self.assertEqual(rights(manifest), "review")
            for kind in ("art", "chat", "drives", "attachments"):
                extra = dict(manifest["files"][0], id="unlisted", kind=kind)
                self.assertEqual(rights(dict(manifest, files=manifest["files"]+[extra])), "hold")
            for change in (dict(offer=offers.STUDIO_SCOPE), dict(privacy_review=None), dict(pilot_review={}),
                           dict(attachments=["image"]), dict(recipient="Different buyer")):
                self.assertEqual(rights(dict(manifest, **change)), "hold")
            manifest["files"][1]["attachments"] = ["image"]
            self.assertEqual(rights(manifest), "hold")

"""Disposable authority records and independent terms decisions. No external calls."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from studio import authority, cases, checkpoints as gates, clock, offers, review
if __package__:
    from . import test_flow_cli as fixture
else:
    import test_flow_cli as fixture


def proof(record, status="verified", role="holder", **overrides):
    """An invented review, bound to an isolated opportunity and the test clock."""
    verified=status=="verified"
    kinds=offers.load(record["offer"])["required_kinds"]
    row=dict(namespace="operator",group=record["group"],channel=record["channel"],
             method=record["method"],offer=record["offer"],buyer_scope=record["brief"],
             permission_ref=record["route"]["permission_ref"],reviewed=True,review_ref="review-91",
             reviewer="reviewer-8",reviewed_on=clock.today().isoformat(),status=status,
             reason=None if verified else "declined" if status=="declined" else "wrong_holder",
             role=role if verified else None,
             title_ref=(record["route"].get("title_ref") or "title-3") if verified else None,
             signatory_ref="signatory-3" if verified else None,
             mandate_ref="license-mandate-5" if verified and role=="mandate" else None,
             rights={kind:"proof-"+kind for kind in kinds} if verified else {})
    row.update({k:record["prospect"][k] for k in ("studio","game","legal_entity","recipient_ref")})
    return dict(row,**overrides)


class AuthorityReview(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        for guard in (patch.object(gates,"ROOT",self.root/"cases"),
                      patch("socket.socket.connect",side_effect=AssertionError("offline only")),
                      patch("studio.connectors._http",side_effect=AssertionError("offline only"))):
            guard.start()
            self.addCleanup(guard.stop)
        self.folder=gates.ROOT/"org-3"
        self.file=self.folder/"opportunity.json"
        self.brief=dict(request_ref="request-3",recipient="Fictional Lab",buyer_role="direct_licensee",
                        use="evaluation",access="recipient_only",duration_days=180)

    def begin(self,method="desk",approach=None,**extra):
        row=dict(fixture.reviewed_candidate(),**extra)
        if row.setdefault("feedback_until",fixture.day(365)) is None:
            del row["feedback_until"]
        cases.new("org-3",[row],1,method=method,approach=approach,channel="desk",profile="code-and-art-v1",brief=self.brief)
        record=cases.read(self.file)
        record["route"]["permission_ref"]="permission-3"
        review.write(self.file,record)
        cases.sync("org-3")
        return record

    def terms(self,quoted=True,quote_day=8):
        record=cases.read(self.file)
        record["terms"].update(contacted_on=fixture.day(0),manual_contact_ref="contact-3",replied_on=fixture.day(3))
        if quoted:
            record["terms"].update(qualified_quote_on=fixture.day(quote_day),quote_ref="quote-3",
                entity_ref="entity-3",commercial_ref="scope-3",amount_minor=10000,currency="USD",
                pricing_model="fixed",exclusivity="non_exclusive")
        review.write(self.file,record)
        cases.sync("org-3")
        return record

    def approve(self,stage,n):
        state=gates.checkpoint("org-3",stage=stage)
        self.assertEqual(state["stage"],stage)
        self.assertFalse(state["sending_enabled"] or state["purchase_enabled"] or state["clearance_granted"])
        gates.checkpoint("org-3",stage=stage,decision="approve",reviewer="reviewer-"+str(n),
                         minutes=5,confirm=state["fingerprint"])
        return state["fingerprint"]

    def observation(self):
        return authority.observation(gates.observation("org-3"))

    def test_post_contact_access_binds_terms_and_never_grants_delivery_credit(self):
        with clock.at(fixture.day(0)):
            self.begin()
            self.approve("outreach",1)
            self.assertEqual(self.observation()["status"],"pending")
        with clock.at(fixture.day(8)):
            record=self.terms()
            with self.assertRaisesRegex(ValueError,"positive title"):
                gates.checkpoint("org-3",stage="terms")
            cases.attach("org-3",authority=proof(record,role="mandate"))
            self.assertFalse(self.observation()["eligible"])
            with self.assertRaisesRegex(ValueError,"authority reviewer"):
                self.approve("terms",8)
            self.approve("terms",2)
            event=self.observation()
            self.assertEqual((event["status"],event["method"],event["role"]),("verified","desk","mandate"))
            self.assertNotIn("Fictional",json.dumps(event))
            self.assertTrue(event["eligible"])
            self.assertFalse(gates.observation("org-3")["credited"])
            self.assertFalse(gates.lessons()["completed"])
        with clock.at(fixture.day(123)):
            self.assertTrue(self.observation()["eligible"])
            cases.opt_out("org-3")
            self.assertEqual(self.observation()["status"],"suppressed")
            self.assertFalse(self.observation()["eligible"])

    def test_pre_contact_evidence_changes_require_terms_review_and_revoke_removes_label(self):
        with clock.at(fixture.day(0)):
            record=self.begin("publisher")
            cases.attach("org-3",authority=proof(record))
            first=self.approve("outreach",1)
        with clock.at(fixture.day(8)):
            record=self.terms()
            self.approve("terms",2)
            cases.attach("org-3",authority=proof(record,review_ref="review-99"))
            updated=gates.checkpoint("org-3")
            self.assertEqual((updated["stage"],updated["status"]),("terms","changed"))
            self.assertEqual(review.read(self.folder/"reviews.json")[0]["fingerprint"],first)
            self.assertFalse(self.observation()["eligible"])
            latest=self.approve("terms",3)
            self.assertTrue(self.observation()["eligible"])
            gates.checkpoint("org-3",stage="terms",reviewer="reviewer-4",decision="revoke",confirm=latest)
            self.assertFalse(self.observation()["eligible"])

    def test_legacy_case_cannot_be_enrolled_after_the_fact(self):
        with clock.at(fixture.day(0)):
            r=self.begin(None)
            self.approve("outreach",1)
            self.assertEqual(self.observation()["status"],"untracked")
            r.update(method="archive",approach="standard",assigned_on=fixture.day(0),authority=None)
            with self.assertRaisesRegex(ValueError,"method"):
                cases.attach("org-3",authority=proof(r))
            review.write(self.file,r)
            review.write(self.folder/"assignment.json",authority.assignment(r))
            with self.assertRaisesRegex(ValueError,"method"):
                cases.sync("org-3")

    def test_cannot_remove_an_assignment_or_bypass_missing_authority(self):
        with clock.at(fixture.day(0)):
            r=self.begin("inbound")
            self.approve("outreach",1)
            review.write(self.file,dict(r,method="direct"))
            with self.assertRaisesRegex(ValueError,"method"):
                cases.sync("org-3")
            for k in ("method","approach","authority","assigned_on"):
                del r[k]
            review.write(self.file,r)
            with self.assertRaisesRegex(ValueError,"method"):
                cases.sync("org-3")
            self.assertFalse(self.observation()["eligible"])

    def test_approach_requires_a_tracked_case_and_is_frozen_outside_the_draft(self):
        with clock.at(fixture.day(0)):
            with self.assertRaisesRegex(ValueError,"approach"):
                self.begin(None,"narrow")
            with self.assertRaisesRegex(ValueError,"approach"):
                self.begin("desk","unknown")
            r=self.begin("desk","narrow")
            self.approve("outreach",1)
            packet=cases.read(self.folder/"preview.json")
            self.assertEqual(packet["assignment"]["approach"],"narrow")
            self.assertIn(authority.APPROACH_CHECKS["narrow"],packet["operator_checks"])
            self.assertNotIn(authority.APPROACH_CHECKS["narrow"],packet["body"])
            review.write(self.file,dict(r,approach="standard"))
            with self.assertRaisesRegex(ValueError,"assignment"):
                cases.sync("org-3")

    def test_incomplete_conflicting_and_synthetic_claims_are_held(self):
        with clock.at(fixture.day(0)):
            r=self.begin()
            for change in (dict(namespace="simulation"),dict(reviewed=1),dict(legal_entity="Another"),
                    dict(studio="Another"),dict(game="Another"),dict(group="org-7"),dict(channel="direct"),
                    dict(method="archive"),dict(reviewed_on=fixture.day(-1)),dict(reviewed_on=fixture.day(1)),
                    dict(permission_ref="permission-9"),dict(recipient_ref="route-8"),
                    dict(buyer_scope=dict(self.brief,duration_days=90)),dict(rights={"code":"code-2"}),
                    dict(rights={"code":"code-2","art":"code-2"}),dict(rights={"code":"code-2","art":"TODO"}),
                    dict(role="introducer"),dict(signatory_ref=None),dict(title_ref="unknown"),
                    dict(mandate_ref="mandate-3"),dict(reason="no_response"),
                    dict(extra={"synthetic":True})):
                with self.subTest(change=change),self.assertRaisesRegex(ValueError,"authority"):
                    cases.attach("org-3",authority=proof(r,**change))
            with self.assertRaisesRegex(ValueError,"references"):
                cases.attach("org-3",authority=proof(r,role="mandate",mandate_ref=None))
            self.assertIn("opportunity.json recheck.authority",cases.status("org-3")["missing"])
            cases.attach("org-3",authority=proof(r))
            self.approve("outreach",1)

    def test_expired_evidence_feedback_limit_and_reviewer_conflicts(self):
        with clock.at(fixture.day(0)):
            r=self.begin(feedback_until=fixture.day(100))
            cases.attach("org-3",authority=proof(r))
            self.approve("outreach",1)
        with clock.at(fixture.day(91)):
            r=self.terms(quote_day=91)
            self.assertEqual(self.observation()["status"],"expired")
            cases.attach("org-3",authority=proof(r,reviewer="reviewer-1"))
            with self.assertRaisesRegex(ValueError,"outreach reviewer"):
                gates.checkpoint("org-3",stage="terms")
            cases.attach("org-3",authority=proof(r))
            self.approve("terms",2)
            self.assertTrue(self.observation()["eligible"])
        with clock.at(fixture.day(101)):
            self.assertFalse(self.observation()["eligible"])
            self.assertEqual(self.observation()["status"],"expired")

    def test_absent_feedback_permission_does_not_prevent_review_but_excludes_learning(self):
        with clock.at(fixture.day(0)):
            self.begin(feedback_until=None)
            self.approve("outreach",1)
        with clock.at(fixture.day(8)):
            record=self.terms()
            cases.attach("org-3",authority=proof(record))
            self.approve("terms",2)
            event=self.observation()
            self.assertEqual(event["status"],"verified")
            self.assertFalse(event["eligible"] or event["feedback_allowed"])
            record=cases.read(self.file)
            record["outcome"].update(observed_on=fixture.day(8),reason="declined",outcome_ref="decision-3")
            review.write(self.file,record)
            cases.sync("org-3")
            self.approve("final",4)
            self.assertFalse(gates.observation("org-3")["credited"])

    def test_proof_without_a_reply_cannot_count_as_access_or_as_a_loss(self):
        with clock.at(fixture.day(0)):
            record=self.begin()
            cases.attach("org-3",authority=proof(record))
            self.approve("outreach",1)
        with clock.at(fixture.day(8)):
            record=self.terms(False)
            record["terms"]["replied_on"]=None
            review.write(self.file,record)
            cases.sync("org-3")
            self.approve("terms",2)
            self.assertEqual(self.observation()["status"],"pending")
            self.assertFalse(self.observation()["eligible"])
            from studio import funnel
            summary=funnel.report()
            self.assertFalse(summary["summary"]["counts"]["verified_access"])
            self.assertEqual(summary["access_learning"]["cohorts"][0]["arms"][0]["access"]["pending"],1)

    def test_access_must_precede_initial_quote_but_a_correction_can_be_rereviewed(self):
        with clock.at(fixture.day(0)):
            self.begin("archive")
            self.approve("outreach",1)
        with clock.at(fixture.day(12)):
            r=self.terms()
            cases.attach("org-3",authority=proof(r))
            with self.assertRaisesRegex(ValueError,"first qualified quote"):
                gates.checkpoint("org-3",stage="terms")
            cases.attach("org-3",authority=proof(r,reviewed_on=fixture.day(7)))
            self.approve("terms",2)
        with clock.at(fixture.day(15)):
            cases.attach("org-3",authority=proof(r,review_ref="review-56"))
            self.assertFalse(self.observation()["eligible"])
            self.approve("terms",3)
            self.assertTrue(self.observation()["eligible"])
            r=cases.read(self.file)
            r["terms"]["amount_minor"]+=1
            review.write(self.file,r)
            cases.sync("org-3")
            with self.assertRaisesRegex(ValueError,"first qualified quote"):
                gates.checkpoint("org-3",stage="terms")

    def test_negative_evidence_cannot_be_closed_as_silence_or_an_unrelated_blocker(self):
        with clock.at(fixture.day(0)):
            self.begin("archive")
            self.approve("outreach",1)
        with clock.at(fixture.day(8)):
            r=self.terms(False)
            cases.attach("org-3",authority=proof(r,"declined"))
            self.approve("terms",2)
            r=cases.read(self.file)
            for reason in ("silence","authority","price","declined"):
                r["outcome"].update(observed_on=fixture.day(8),outcome_ref="decision-3",reason=reason)
                review.write(self.file,r)
                cases.sync("org-3")
                if reason!="declined":
                    with self.assertRaisesRegex(ValueError,"matching disposition"):
                        gates.checkpoint("org-3",stage="final")
                    self.assertFalse(self.observation()["eligible"])
            self.approve("final",4)
            self.assertTrue(self.observation()["eligible"])

    def test_reviewed_no_and_wrong_holder_are_distinct_from_pending(self):
        for kind in ("declined","unverified",None):
            with self.subTest(kind=kind),patch.object(gates,"ROOT",self.root/str(kind)/"cases"):
                self.folder=gates.ROOT/"org-3"
                self.file=self.folder/"opportunity.json"
                with clock.at(fixture.day(0)):
                    self.begin("partner")
                    self.approve("outreach",1)
                with clock.at(fixture.day(8)):
                    r=self.terms(False)
                    if kind:
                        cases.attach("org-3",authority=proof(r,kind))
                        with self.assertRaisesRegex(ValueError,"stop the approach"):
                            gates.checkpoint("org-3",stage="outreach")
                    self.approve("terms",2)
                    self.assertEqual(self.observation()["eligible"],bool(kind))
                    self.assertEqual(self.observation()["status"],kind or "pending")
                    self.terms()
                    with self.assertRaisesRegex(ValueError,"positive title"):
                        gates.checkpoint("org-3",stage="terms")

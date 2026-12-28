"""The prospective protocol runs only in throwaway case folders with fictional evidence."""
from contextlib import redirect_stdout
from io import StringIO
import json
import sys
import unittest
from unittest.mock import patch

from studio import buyer_field as field, buyer_tasks, cases, checkpoints as gates, clock, review

if __package__:
    from . import test_authority as auth
else:
    import test_authority as auth

day = auth.fixture.day


class BuyerField(unittest.TestCase):
    # Share the authority tests' disposable case setup and network guards.
    setUp = auth.AuthorityReview.setUp
    begin = auth.AuthorityReview.begin
    terms = auth.AuthorityReview.terms
    approve = auth.AuthorityReview.approve

    def record(self,kind="assign",value="paired",n=1,reviewer=9):
        return field.record("org-3",kind,value,f"reviewer-{reviewer}",f"buyer-{n}")

    def enroll(self,design="paired"):
        with clock.at(day(0)):
            self.begin(approach="narrow")
            self.approve("outreach",1)
            return self.record(value=design)

    def qualify(self):
        with clock.at(day(8)):
            r=self.terms()
            cases.attach("org-3",authority=auth.proof(r))
            self.approve("terms",2)

    def close(self,**details):
        r=cases.read(self.file)
        r["outcome"].update(details)
        review.write(self.file,r)
        cases.sync("org-3")

    def one(self):
        report=field.report()
        self.assertFalse(report["incomplete"])
        self.assertNotIn("Tide",json.dumps(report))
        self.assertNotIn("reviewer-",json.dumps(report))
        self.assertNotIn("buyer-",json.dumps(report))
        self.assertEqual(len(report["cohorts"]),1)
        return report["cohorts"][0]["counts"]

    def test_cli_has_no_arm_override_and_freezes_a_prospective_assignment(self):
        with clock.at(day(0)):
            self.begin(approach="narrow")
            with self.assertRaises(ValueError):
                self.record()
            self.approve("outreach",1)
            args=["buyer_field","assign","org-3","paired","--reviewer","reviewer-9","--ref","buyer-1"]
            with patch.object(sys,"argv",args), redirect_stdout(StringIO()) as out:
                field.main()
            result=json.loads(out.getvalue())
            self.assertEqual(result["arm"],field._arm("org-3","paired"))
            self.assertFalse(result["sending_enabled"] or result["purchase_enabled"] or result["automatic_activation"])
            with self.assertRaises(ValueError):
                self.record(value="factorial")
            self.assertEqual(self.one()["unresolved"],1)
            self.assertEqual(self.one()["immature"],1)
            self.assertEqual(set(field._arm(f"org-{n}","factorial") for n in range(1,301)),set(buyer_tasks.ARMS))
            path=self.folder/"buyer_assign.json"
            row=cases.read(path)
            review.write(path,dict(row,value="factorial"))
            self.assertTrue(field.report()["incomplete"])
            self.assertFalse(field.report()["cohorts"])

    def test_no_consent_legacy_standard_or_retrospective_enrollment(self):
        for label,method,approach,until in (("untracked",None,None,day(365)), ("other","desk","standard",day(365)),
                                            ("no_feedback","desk","narrow",None),("observed","desk","narrow",day(365))):
            with self.subTest(label),clock.at(day(0)),patch.object(gates,"ROOT",self.root/label/"cases"):
                self.folder=gates.ROOT/"org-3"
                self.file=self.folder/"opportunity.json"
                self.begin(method,approach,feedback_until=until)
                self.approve("outreach",1)
                if label=="observed":
                    with clock.at(day(3)):
                        self.terms(False)
                        with self.assertRaisesRegex(ValueError,"before any contact"):
                            self.record()
                else:
                    with self.assertRaises(ValueError):
                        self.record()
                self.assertFalse((self.folder/"buyer_assign.json").exists())

    def test_current_case_outcomes_and_decline_reasons_require_independent_evidence(self):
        self.enroll()
        with clock.at(day(1)):
            with self.assertRaises(ValueError):
                self.record("concern","budget",1)
            self.record("concern","budget",2)
            with self.assertRaises(ValueError):
                self.record("concern","proof",3)
        self.qualify()
        with clock.at(day(9)):
            self.assertEqual(self.one()["quoted"],1)
            self.assertEqual(self.one()["stated_budget"],1)
            with self.assertRaises(ValueError):
                self.record("decline","budget",4)
            self.close(observed_on=day(9),reason="price",outcome_ref="decision-3")
            self.approve("final",3)
            self.assertEqual(self.one()["declined_or_blocked"],1)
            self.assertNotIn("buyer_declined_budget",self.one())
            for n in (2,3):
                with self.assertRaises(ValueError):
                    self.record("decline","budget",4,n)
            # A known studio refusal must never be recycled as a buyer objection.
            original=gates._read
            def seller_refused(folder,name):
                obj=original(folder,name)
                if name=="opportunity":
                    obj["studio_register"]={"records":[{"events":{"declined":{"on":day(9)}}}]}
                return obj
            with patch.object(gates,"_read",side_effect=seller_refused):
                with self.assertRaises(ValueError):
                    self.record("decline","adoption",4)
            self.record("decline","adoption",4)
            self.assertEqual(self.one()["buyer_declined_adoption"],1)
            self.assertEqual(self.one()["accepted"],0)
            self.assertEqual(self.one()["unresolved"],0)
            approval=gates._latest(gates.observation("org-3")["history"],"final")
            gates.checkpoint("org-3",stage="final",decision="revoke",reviewer="reviewer-3",confirm=approval["fingerprint"])
            self.assertFalse(field.report()["cohorts"])

    def test_prospective_cluster_freezes_25_distinct_groups_and_five_holds(self):
        groups=[]
        with clock.at(day(0)):
            for n in range(1,26):
                group=f"org-{n}"
                groups.append(group)
                host=f"invented{n}.example.org"
                page=f"https://{host}/business"
                row=dict(auth.fixture.reviewed_candidate(),studio=f"Fictional Studio {n}",
                         legal_entity=f"Fictional Studio {n} Ltd",recipient_ref=f"route-{n}",
                         source_contact=page,contact=page,domain=host,feedback_until=day(365),
                         sources=[dict(label="Business contact page",url=page)])
                cases.new(group,[row],1,method="desk",approach="narrow",channel="desk",
                          profile="code-and-art-v1",brief=self.brief)
                file=gates.ROOT/group/"opportunity.json"
                r=cases.read(file)
                r["route"]["permission_ref"]=f"permission-{n}"
                review.write(file,r)
                cases.sync(group)
                pending=gates.checkpoint(group,stage="outreach")
                gates.checkpoint(group,stage="outreach",decision="approve",reviewer="reviewer-1",
                                 minutes=5,confirm=pending["fingerprint"])
            def assign(gs):
                return field.register_batch("batch-1",gs,5,"reviewer-9","buyer-1")
            self.assertRaises(ValueError,assign,groups[:-1])
            self.assertRaises(ValueError,assign,groups[:-1]+groups[:1])
            result=assign(groups)
            self.assertEqual(result["assigned"],25)
            self.assertRaises(ValueError,assign,groups)
            self.assertRaises(ValueError,self.record)
            self.assertEqual(self.record("concern","budget",2)["arm"],result["arm"])
            snapshot=field.report()
            self.assertTrue(snapshot["incomplete"])
            self.assertEqual(len(snapshot["cohorts"]),1)
            self.assertEqual(snapshot["cohorts"][0]["counts"]["assigned"],25)
            self.assertIsNone(snapshot["batches"][0]["empty_rate"])
            self.assertEqual(snapshot["batches"][0]["counts"]["held"],5)
            self.assertNotIn("org-",json.dumps(snapshot))
            cases.opt_out("org-3")
            self.assertEqual(field.report()["withheld"],1)

    def test_cluster_never_imputes_missing_cases_as_an_empty_batch(self):
        plans={"batch-2":dict(scope="sample",at=day(0)+"T00:00:00+00:00",held=5,
                              assignments={f"org-{n}":{} for n in range(1,26)})}
        cases_seen={k:dict(accepted=0,unresolved=0) for k in plans["batch-2"]["assignments"]}
        def score():
            return field.buyer_clusters.summarize(plans,cases_seen,field._arm)[0]
        with clock.at(day(364)):
            self.assertIsNone(score()["empty_rate"])
            self.assertIsNone(score()["mature_empty_bounds"])
        with clock.at(day(365)):
            self.assertEqual(score()["empty_rate"],1)
            self.assertEqual(score()["mature_empty_bounds"],[1,1])
            cases_seen["org-1"]["unresolved"]=1
            self.assertIsNone(score()["empty_rate"])
            self.assertEqual(score()["mature_empty_bounds"],[0,1])
            cases_seen["org-2"]["accepted"]=1
            self.assertEqual(score()["empty_rate"],0)
            cases_seen.pop("org-3")
            self.assertIsNone(score()["empty_rate"])
            self.assertEqual(score()["counts"]["withheld"],1)

    def test_rehearsal_keeps_arms_separate_and_evidence_before_decisions(self):
        with patch.object(field,"_arm",return_value=buyer_tasks.FULL):
            result=self.enroll()
            self.assertEqual(len(result["operator_checks"]),3)
            with clock.at(day(1)):
                out=self.record("concern","proof",2)
                self.assertEqual(len(out["operator_checks"]),4)
                with self.assertRaises(ValueError):
                    self.record("buyer","used",3)
                with self.assertRaises(ValueError):
                    self.record("scope","used",4)
            with clock.at(day(4)):
                r=self.terms(False)
                cases.attach("org-3",authority=auth.proof(r))
                self.record("scope","used",4)
                self.record("quote","used",5)
            with clock.at(day(8)):
                self.terms()
                self.approve("terms",2)
            with clock.at(day(9)):
                self.record("buyer","used",6)
                for step in field.STEPS:
                    self.assertEqual(self.one()["used_"+step],1)
                self.assertFalse(self.one()["accepted"])

    def test_unspecified_and_authority_failures_are_not_buyer_declines(self):
        with patch.object(field,"_arm",return_value="control"):
            self.enroll()
            with clock.at(day(1)):
                with self.assertRaises(ValueError):
                    self.record("scope","used",3)
            with clock.at(day(8)):
                r=self.terms(False)
                cases.attach("org-3",authority=auth.proof(r,"unverified"))
                self.approve("terms",2)
                self.close(observed_on=day(8),reason="authority",outcome_ref="decision-3")
                self.approve("final",4)
                self.assertEqual(self.one()["authority_stop"],1)
                self.assertEqual(self.one()["quoted"],0)
                with self.assertRaises(ValueError):
                    self.record("decline","authority",4)
                self.record("stop","rights",5)
                self.assertEqual(self.one()["mandatory_stop_rights"],1)

    def test_expiry_and_opt_out_remove_the_case_at_replay(self):
        self.enroll()
        with clock.at(day(366)):
            self.assertFalse(field.report()["cohorts"])
        with clock.at(day(3)):
            cases.opt_out("org-3")
            self.assertFalse(field.report()["cohorts"])
            with self.assertRaises(ValueError):
                self.record("concern","other",2)

    def test_verified_delivery_needs_real_fixture_files_and_final_review(self):
        self.enroll()
        self.qualify()
        with clock.at(day(10)):
            with self.assertRaises(ValueError):
                self.record("concern","adoption",2)
        delivery=self.root/"fixture"
        with clock.at(day(46)):
            schedule=auth.fixture.imported_schedule(self.brief,delivery,profile="code-and-art-v1")
            cases.attach("org-3",schedule=schedule)
            self.close(observed_on=day(46),signed_on=day(45),reason="open",outcome_ref="decision-3",
                       technical_ref="technical-3",legal_ref="legal-3")
            gates.verify_package("org-3",delivery,"reviewer-3")
            self.assertEqual(self.one()["accepted"],0)
        with clock.at(day(70)):
            self.close(observed_on=day(70),accepted_on=day(70),reason="accepted")
            self.approve("final",4)
            self.assertEqual(self.one()["signed"],1)
            self.assertEqual(self.one()["accepted"],1)
            self.assertEqual(self.one()["logged_minutes"],15)
            next(delivery.iterdir()).write_bytes(b"changed")
            self.assertFalse(field.report()["cohorts"])

"""Local operator handoffs. Only invented, isolated field cases are exercised."""
from contextlib import redirect_stdout
from io import StringIO
import json
import sys
import unittest
from unittest.mock import patch

from studio import buyer_field, buyer_tasks, cases, checkpoints as gates, clock, review, reuse_field as field

if __package__:
    from . import test_authority as auth, test_buyer_field as prior
else:
    import test_authority as auth, test_buyer_field as prior


day=auth.fixture.day


class ReuseField(unittest.TestCase):
    setUp=auth.AuthorityReview.setUp
    begin=auth.AuthorityReview.begin
    terms=auth.AuthorityReview.terms
    approve=auth.AuthorityReview.approve
    enroll=prior.BuyerField.enroll
    record=prior.BuyerField.record
    close=prior.BuyerField.close

    def start(self,arm=buyer_tasks.FULL):
        force=patch.object(buyer_field,"_arm",return_value=arm)
        force.start()
        self.addCleanup(force.stop)
        self.enroll()

    def prepare(self,need="budget"):
        self.start()
        with clock.at(day(0)):
            field.enroll("org-3","reviewer-9","study-1")
            self.record("concern",need,2)
        with clock.at(day(4)):
            row=self.terms(False)
            cases.attach("org-3",authority=auth.proof(row))

    def plan(self,stage="scope",revision="revision-3"):
        return field.run("org-3",stage,revision)

    def receipt(self,n,plan,minutes,**values):
        row=dict(plan["template"],reviewed=True,fit_confirmed=True,reviewer="reviewer-5",source_ref=f"work-{n}")
        row.update(values)
        review.write(self.folder/f"prep-{n}.json",row)
        cases.minutes("org-3",plan["activity_task"],minutes)

    def apply(self,n,stage="scope",line=None,revision="revision-3"):
        return field.run("org-3",stage,revision,receipt=f"prep-{n}",line=n if line is None else line)

    def test_prefill_copies_only_case_context_and_activity_line_is_returned(self):
        self.prepare()
        with clock.at(day(4)):
            args=["reuse_field","plan","org-3","scope","revision-3","--template","prep-1"]
            with patch.object(sys,"argv",args),redirect_stdout(StringIO()) as out:
                field.main()
            plan=json.loads(out.getvalue())
            path=self.folder/plan["unreviewed_form"]
            form=cases.read(path)
            self.assertEqual(form,plan["template"])
            self.assertFalse(form["reviewed"])
            self.assertFalse(form["fit_confirmed"])
            self.assertIsNone(form["reviewer"])
            self.assertRaises(ValueError,field.run,"org-3","scope","revision-3",template="../prep-2")
            self.assertRaises(ValueError,field.run,"org-3","scope","revision-3",template="prep-1")
            self.assertEqual(cases.read(path),form)
            self.assertEqual(field.run("org-3")["entries"],0)
            cases.minutes("org-3","screen",5)
            result=cases.minutes("org-3","coverage",3)
            self.assertEqual(result["line"],2)
            self.assertNotIn("line",cases.read(self.folder/"activity.json")[1])
            self.assertRaises(ValueError,self.apply,1,line=result["line"])
            form.update(reviewed=True,fit_confirmed=True,reviewer="reviewer-5",
                        source_ref="work-1",covered=["scope_example"])
            review.write(path,form)
            self.assertEqual(self.apply(1,line=result["line"])["status"],"reuse")
            self.assertRaises(ValueError,field.run,"org-3","scope","revision-3",template="prep-2")

    def test_reuse_and_one_gap_step_bind_actual_minutes_once(self):
        self.prepare()
        with clock.at(day(4)):
            plan=self.plan()
            self.assertEqual(plan["status"],"review_coverage")
            self.receipt(1,plan,2,covered=["scope_example"],gaps=["scope_boundary","scope_fixture"])
            nxt=self.apply(1)
            self.assertEqual(nxt["next_step"],"scope_boundary")
            self.receipt(2,nxt,5)
            self.assertRaises(ValueError,self.apply,2,line=1)
            self.assertEqual(self.apply(2)["status"],"completed")
            self.assertRaises(ValueError,self.apply,2)
            self.assertEqual(self.plan()["status"],"completed")
            self.assertEqual(self.plan(revision="revision-4")["status"],"review_coverage")
            self.assertEqual(field.run("org-3")["logged_minutes"],7)
            self.assertEqual(len(cases.read(self.folder/"activity.json")),2)
            self.assertFalse((self.folder/"buyer_scope.json").exists())
            self.record("scope","used",4)
            self.assertEqual(self.plan()["status"],"already_recorded")
            quote=self.plan("quote")
            self.receipt(3,quote,3,covered=["quote_totals"],scope_confirmed=True)
            self.assertEqual(self.apply(3,"quote")["status"],"reuse")
            self.assertRaises(ValueError,self.plan,"scope")
            self.assertEqual(field.run("org-3")["minutes_by_stage"],dict(scope=7,quote=3))
            self.assertFalse((self.folder/"buyer_quote.json").exists())

    def test_default_and_fresh_buyer_approval_with_no_automatic_gate(self):
        self.prepare()
        with clock.at(day(4)):
            plan=self.plan()
            self.receipt(1,plan,1,gaps=["scope_fixture"])
            self.assertEqual(self.apply(1)["next_step"],"scope_example")
            self.assertRaises(ValueError,self.plan,"buyer")
        with clock.at(day(8)):
            self.terms()
            self.assertRaises(ValueError,self.plan,"buyer")
            self.approve("terms",2)
            self.assertRaises(ValueError,self.plan,"scope")
            plan=self.plan("buyer")
            self.assertIn("payment",plan["checks"]["buyer_gap"])
            self.receipt(2,plan,3,covered=["buyer_packet"],gaps=["buyer_gap"])
            result=self.apply(2,"buyer")
            self.assertEqual(result["next_step"],"buyer_gap")
            self.assertFalse(any(result[k] for k in ("sending_enabled","purchase_enabled",
                                                      "clearance_granted","automatic_activation")))
            self.assertEqual(gates.observation("org-3")["approved"],["outreach","terms"])
            self.assertFalse(gates.observation("org-3")["credited"])
            self.close(observed_on=day(8),reason="price",outcome_ref="decision-3")
            self.assertRaises(ValueError,self.plan,"buyer")

    def test_buyer_report_separates_enrollment_and_counts_preparation_only_once(self):
        self.prepare()
        with clock.at(day(4)):
            self.receipt(1,self.plan(),2,covered=["scope_example"],gaps=["scope_fixture"])
            nxt=self.apply(1)
            self.receipt(2,nxt,5)
            self.apply(2)
            self.receipt(3,self.plan("quote"),1,covered=["quote_totals"],scope_confirmed=True)
            self.apply(3,"quote")
            summary=buyer_field.report()
            self.assertFalse(summary["incomplete"])
            cohort,=summary["cohorts"]
            self.assertEqual(cohort["reuse_study"],"study-1")
            c=cohort["counts"]
            self.assertEqual((c["coverage_checks"],c["prior_work_reused"],c["gap_tasks_proposed"]),(2,2,1))
            self.assertEqual(c["preparation_minutes"],8)
            self.assertEqual(c["gap_tasks_completed"],1)
            self.assertEqual(c["logged_minutes"],5+8)  # Five minutes on the original manual review.
            source=self.folder/"prep-1.json"
            review.write(source,{"invalid":True})
            self.assertEqual(buyer_field.report()["withheld"],1)
            source.unlink()
            self.assertFalse(buyer_field.report()["cohorts"])
            self.assertTrue(buyer_field.report()["incomplete"])

    def test_orphaned_receipts_cannot_enter_the_ordinary_cohort(self):
        self.prepare()
        with clock.at(day(4)):
            self.receipt(1,self.plan(),2,covered=["scope_example"])
            self.apply(1)
            (self.folder/"preparation.json").unlink()
            snapshot=buyer_field.report()
            self.assertFalse(snapshot["cohorts"])
            self.assertEqual(snapshot["withheld"],1)

    def test_batch_with_mixed_enrollment_never_supplies_an_empty_rate(self):
        assignments={f"org-{n}":{} for n in range(1,26)}
        batch={"batch-1":dict(scope="example",at=day(0)+"T00:00:00+00:00",held=5,assignments=assignments)}
        outcomes={k:dict(accepted=0,unresolved=0) for k in assignments}
        with clock.at(day(365)):
            def summarize(studies):
                return field.buyer_clusters.summarize(batch,outcomes,buyer_field._arm,studies)[0]
            all_reuse=dict.fromkeys(assignments,"study-1")
            self.assertEqual(summarize(all_reuse)["empty_rate"],1)
            self.assertEqual(summarize(all_reuse)["reuse_study"],"study-1")
            all_reuse.pop("org-1")
            mixed=summarize(all_reuse)
            self.assertIsNone(mixed["empty_rate"])
            self.assertEqual(mixed["counts"]["withheld"],1)

    def test_stale_claims_foreign_keys_and_missing_source_fail_closed(self):
        self.prepare()
        with clock.at(day(4)):
            plan=self.plan()
            for i,overrides in enumerate((dict(covered=["quote_totals"]),dict(group="org-8"),
                       dict(covered=["scope_example"],gaps=["scope_example"]),dict(revision="revision-9"),
                       dict(snapshot="bogus"),dict(namespace="simulation"),dict(reviewed=False),
                       dict(simulation=True),dict(reviewed_on=day(3))),1):
                self.receipt(i,plan,2,**overrides)
                self.assertRaises(ValueError,self.apply,i)
            self.receipt(10,plan,2,covered=["scope_example"])
            self.assertEqual(self.apply(10)["status"],"reuse")
            path=self.folder/"prep-10.json"
            original=cases.read(path)
            review.write(path,dict(original,covered=[]))
            self.assertRaises(ValueError,self.plan)
            review.write(path,original)
            path.unlink()
            self.assertRaises(ValueError,self.plan)

    def test_changed_time_or_receipt_invalidates_register(self):
        self.prepare()
        with clock.at(day(4)):
            self.receipt(1,self.plan(),3,covered=["scope_example"])
            self.apply(1)
            path=self.folder/"activity.json"
            logged=cases.read(path)
            review.write(path,[dict(logged[0],minutes=90)])
            self.assertRaises(ValueError,field.run,"org-3")
            review.write(path,logged)
            record=cases.read(self.folder/"preparation.json")
            review.write(self.folder/"preparation.json",dict(record,entries=[]))
            self.assertRaises(ValueError,self.plan)

    def test_assignment_and_eligibility_are_checked_before_any_work(self):
        self.start()
        with clock.at(day(0)):
            self.assertRaises(ValueError,self.plan)
            field.enroll("org-3","reviewer-9","study-1")
            self.assertRaises(ValueError,self.plan)
            self.assertRaises(ValueError,field.enroll,"org-3","reviewer-9","study-2")
        with clock.at(day(4)):
            row=self.terms(False)
            cases.attach("org-3",authority=auth.proof(row,"unverified"))
            self.assertRaises(ValueError,self.plan)

    def test_control_not_enrolled(self):
        self.start("control")
        with clock.at(day(0)):
            self.assertRaises(ValueError,field.enroll,"org-3","reviewer-9","study-1")
            self.assertFalse((self.folder/"preparation.json").exists())

    def test_fit_and_scope_must_be_confirmed_and_unknown_needs_remain_unknown(self):
        self.prepare(need="unknown")
        with clock.at(day(4)):
            self.receipt(1,self.plan(),4,fit_confirmed=False)
            self.assertRaises(ValueError,self.apply,1)
            self.receipt(2,self.plan("quote"),2)
            self.assertRaises(ValueError,self.apply,2,"quote")
        with clock.at(day(8)):
            self.terms()
            self.approve("terms",2)
            self.assertRaises(ValueError,self.plan,"buyer")

    def test_revocation_invalidates_a_previously_reusable_packet(self):
        self.prepare()
        with clock.at(day(8)):
            self.terms()
            fingerprint=self.approve("terms",2)
            self.receipt(1,self.plan("buyer"),4,covered=["buyer_packet"])
            self.assertEqual(self.apply(1,"buyer")["status"],"reuse")
            gates.checkpoint("org-3",stage="terms",decision="revoke",reviewer="reviewer-2",confirm=fingerprint)
            self.assertRaises(ValueError,self.plan,"buyer")

    def test_no_late_enrollment(self):
        self.start()
        with clock.at(day(4)):
            self.terms(False)
            self.assertRaises(ValueError,field.enroll,"org-3","reviewer-9","study-1")

    def test_expiry_withdrawal_and_cli(self):
        self.prepare()
        with clock.at(day(4)):
            args=["reuse_field","plan","org-3","scope","revision-3"]
            with patch.object(sys,"argv",args),redirect_stdout(StringIO()) as out:
                field.main()
            result=json.loads(out.getvalue())
            self.assertEqual(result["status"],"review_coverage")
            self.assertNotIn("Tide",out.getvalue())
            self.assertNotIn("example.org",out.getvalue())
            self.receipt(1,result,1,covered=["scope_example"])
            self.apply(1)
        with clock.at(day(95)):
            self.assertRaises(ValueError,self.plan)
        with clock.at(day(366)):
            self.assertRaises(ValueError,field.run,"org-3")
        with clock.at(day(5)):
            cases.opt_out("org-3")
            self.assertRaises(ValueError,self.plan)
            self.assertRaises(ValueError,field.run,"org-3")

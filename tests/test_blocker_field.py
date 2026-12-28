"""Independent review of preparation under an opt-in study. Invented cases only."""
from contextlib import redirect_stdout
from io import StringIO
import json
import sys
import unittest
from unittest.mock import patch

from studio import buyer_field, cases, clock, review, reuse_field as field, reuse_tasks as tasks

if __package__:
    from . import test_reuse_field as prior
else:
    import test_reuse_field as prior

day=prior.day


class VerifiedWork(unittest.TestCase):
    # Reuse only the throwaway fixture helpers, including the no-network guards.
    setUp=prior.ReuseField.setUp
    begin=prior.ReuseField.begin
    terms=prior.ReuseField.terms
    approve=prior.ReuseField.approve
    enroll=prior.ReuseField.enroll
    record=prior.ReuseField.record
    start=prior.ReuseField.start
    plan=prior.ReuseField.plan
    receipt=prior.ReuseField.receipt
    apply=prior.ReuseField.apply

    def prepare(self,verified=True):
        self.start()
        with clock.at(day(0)):
            field.enroll("org-3","reviewer-9","study-1",verify_coverage=verified)
            self.record("concern","budget",2)
        with clock.at(day(4)):
            result=self.terms(False)
            cases.attach("org-3",authority=prior.auth.proof(result))

    def source(self,n=1,stage="scope",primary="issue-1",gaps=("issue-1","issue-2"),revision="revision-3"):
        args=("org-3",stage,revision)
        name=f"work-{n}"
        form=field.run(*args,worksheet=name)["template"]
        self.assertFalse(form["reviewed"])
        form.update(reviewer="reviewer-7",reviewed=True,primary=primary,
                    evidence={k:f"evidence-{i}" for i,k in enumerate(form["evidence"],1)},
                    questions=dict(zip(form["questions"],gaps,strict=True)))
        review.write(self.folder/(name+".json"),form)
        return field.run(*args,source=name)

    def counts(self):
        result=buyer_field.report()
        self.assertFalse(result["incomplete"])
        cohort,=result["cohorts"]
        self.assertEqual(cohort["reuse_study"],"verified-v1/study-1")
        self.assertNotIn("reviewer-",json.dumps(result))
        self.assertNotIn("issue-",json.dumps(result))
        return cohort["counts"]

    def test_selector_skips_missing_repeated_and_cross_stage_ids(self):
        for stage in tasks.STAGES:
            a,b,c=tasks.options(stage,"budget")
            def select(ok,gaps):
                return tasks.select_verified(stage,ok,gaps,("issue-1","issue-2"),"budget")
            self.assertEqual(select(False,("issue-3","issue-4")),a)
            self.assertEqual(select(True,("issue-3","issue-4")),b)
            self.assertEqual(select(True,("issue-1","issue-4")),c)
            self.assertIsNone(select(True,("issue-2",None)))
            self.assertIsNone(select(True,("issue-1","issue-2")))
            self.assertRaises(ValueError,select,True,("issue-3",))
            self.assertRaises(ValueError,select,"yes",("issue-3","issue-4"))
        self.assertRaises(ValueError,tasks.select_verified,"buyer",True,(None,None))

    def test_verified_use_requires_current_confirmation_and_one_distinct_task(self):
        self.prepare()
        with clock.at(day(4)):
            self.assertRaises(ValueError,self.record,"scope","used",4)
            plan=self.source()
            self.receipt(1,plan,3,decision="confirm")
            nxt=self.apply(1)
            self.assertEqual((nxt["next_step"],nxt["assigned_issue"]),("scope_fixture","issue-2"))
            self.assertRaises(ValueError,self.record,"scope","used",4)
            self.receipt(2,nxt,4)
            self.assertEqual(self.apply(2)["status"],"completed")
            self.record("scope","used",4)
            plan=self.source(3,"quote","issue-3",("issue-2","issue-1"))
            self.assertEqual(plan["prior_issues"],{"prep-1":["issue-1","issue-2"]})
            self.receipt(3,plan,2,scope_confirmed=True,decision="confirm")
            self.assertEqual(self.apply(3,"quote")["status"],"reuse")
            c=self.counts()
            self.assertEqual(c["confirmed_matches"],2)
            self.assertEqual(c["shared_blockers_skipped"],3)
            self.assertEqual(c["gap_tasks_proposed"],1)
            self.assertEqual(c["gap_tasks_completed"],1)
            self.assertEqual(c["confirmation_minutes"],5)
            self.assertEqual(c["preparation_minutes"],9)
            self.assertEqual(c["logged_minutes"],14)

    def test_false_match_or_missing_coverage_can_only_fall_back_to_primary(self):
        self.prepare()
        with clock.at(day(4)):
            plan=self.source()
            self.receipt(1,plan,3,decision="prepare")
            nxt=self.apply(1)
            self.assertEqual(nxt["next_step"],"scope_example")
            self.assertEqual(nxt["assigned_issue"],"issue-1")
            self.receipt(2,nxt,7)
            self.apply(2)
            self.assertEqual(self.counts()["primary_required"],1)
            self.assertEqual(self.counts()["rejected_candidates"],1)
            self.assertNotIn("prior_work_reused",self.counts())
            self.assertNotIn("gap_tasks_proposed",self.counts())

    def test_short_path_combines_check_and_primary_without_reuse_credit(self):
        self.prepare()
        with clock.at(day(4)):
            self.receipt(1,self.plan(),12,decision="prepared",primary="issue-9")
            self.assertEqual(self.apply(1)["status"],"completed")
            self.record("scope","used",3)
            c=self.counts()
            self.assertEqual(c["combined_primary"],1)
            self.assertEqual(c["used_scope"],1)
            self.assertEqual(c["preparation_minutes"],12)
            self.assertEqual(c["logged_minutes"],17)
            self.assertNotIn("prior_work_reused",c)
            self.assertEqual(self.plan("quote")["prior_issues"],{"prep-1":["issue-9"]})

    def test_cannot_relabel_pending_coverage_as_new_work_or_earn_an_outcome(self):
        self.prepare()
        with clock.at(day(4)):
            candidate=self.source()
            self.receipt(1,candidate,2,decision="prepared")
            self.assertRaises(ValueError,self.apply,1)
            self.receipt(1,self.plan(),2,decision="prepared",primary="issue-1")
            self.assertRaises(ValueError,self.apply,1)
            self.assertRaises(ValueError,self.record,"scope","used",4)
            self.receipt(2,self.plan(),14,decision="prepared",primary="issue-1")
            self.apply(2)
            self.record("scope","used",4)
            self.assertFalse(field.gates.observation("org-3")["credited"])
            self.assertEqual(self.counts()["accepted"],0)
            self.assertEqual(self.counts()["signed"],0)
            self.assertEqual(self.counts()["quoted"],0)

    def test_deleting_preparation_cannot_convert_use_to_legacy_credit(self):
        self.prepare()
        with clock.at(day(4)):
            self.receipt(1,self.source(gaps=(None,None)),2,decision="confirm")
            self.apply(1)
            self.record("scope","used",4)
            for filename in ("preparation.json","prep-1.json","work-1.json"):
                (self.folder/filename).unlink()
            summary=buyer_field.report()
            self.assertEqual(summary["withheld"],1)
            self.assertFalse(summary["cohorts"])

    def test_stale_authority_or_revoked_terms_block_verified_task_use(self):
        self.prepare()
        with clock.at(day(4)):
            self.receipt(1,self.source(gaps=(None,None)),2,decision="confirm")
            self.apply(1)
        with clock.at(day(95)):
            self.assertRaises(ValueError,self.record,"scope","used",4)
        with clock.at(day(8)):
            self.terms()
            fingerprint=self.approve("terms",2)
            self.receipt(2,self.source(2,"buyer","issue-4",(None,None)),3,decision="confirm")
            self.apply(2,"buyer")
            field.gates.checkpoint("org-3",stage="terms",decision="revoke",
                                   reviewer="reviewer-2",confirm=fingerprint)
            self.assertRaises(ValueError,self.record,"buyer","used",5)
            self.assertRaises(ValueError,self.plan,"buyer")

    def test_self_attested_or_changed_source_cannot_cancel_a_primary(self):
        self.prepare()
        with clock.at(day(4)):
            plan=self.source()
            for change in (dict(reviewer="reviewer-7"),dict(fingerprint=None),dict(primary="issue-9"),
                           dict(source_ref="../work-1"),dict(covered=["scope_example"]),dict(gaps=["scope_boundary"])):
                self.receipt(1,plan,3,decision="confirm",**change)
                self.assertRaises(ValueError,self.apply,1)
            self.receipt(1,plan,3,decision="confirm")
            source=self.folder/"work-1.json"
            original=cases.read(source)
            changed=dict(original,primary="issue-3")
            review.write(source,changed)
            self.assertRaises(ValueError,self.apply,1)
            review.write(source,original)
            self.apply(1)
            review.write(source,changed)
            self.assertRaises(ValueError,self.plan)
            self.assertEqual(buyer_field.report()["withheld"],1)
            source.unlink()
            self.assertRaises(ValueError,self.plan)
            self.assertFalse(buyer_field.report()["cohorts"])

    def test_sources_are_bound_to_the_exact_case_stage_revision_and_date(self):
        self.prepare()
        with clock.at(day(4)):
            self.source()
            args=("org-3","scope","revision-3")
            self.assertRaises(ValueError,field.run,*args,source="../work-1")
            self.assertRaises(ValueError,field.run,*args,worksheet="work-1")
            self.assertRaises(ValueError,field.run,*args,source="work-1",worksheet="work-2")
            self.assertRaises(ValueError,field.run,"org-3","scope","revision-4",source="work-1")
            self.assertRaises(ValueError,field.run,"org-3","quote","revision-3",source="work-1")
            path=self.folder/"work-1.json"
            original=cases.read(path)
            for change in (dict(group="org-4"),dict(reviewed=False),dict(evidence={}),dict(namespace="simulation"),
                           dict(questions={"scope_fixture":"issue-1"}),dict(primary="other"),dict(extra=True)):
                review.write(path,dict(original,**change))
                self.assertRaises(ValueError,field.run,*args,source="work-1")
            review.write(path,original)
        with clock.at(day(5)):
            self.assertRaises(ValueError,field.run,*args,source="work-1")
            self.assertEqual(self.plan()["status"],"review_coverage")

    def test_opt_in_is_frozen_and_legacy_cohort_stays_separate(self):
        self.prepare(False)
        with clock.at(day(4)):
            self.assertRaises(ValueError,field.enroll,"org-3","reviewer-7","study-1",verify_coverage=True)
            self.assertRaises(ValueError,field.run,"org-3","scope","revision-3",worksheet="work-1")
            self.receipt(1,self.plan(),2,covered=["scope_example"])
            self.assertEqual(self.apply(1)["status"],"reuse")
            row,=buyer_field.report()["cohorts"]
            self.assertEqual(row["reuse_study"],"study-1")
            self.assertNotIn("confirmed_matches",row["counts"])

    def test_new_revision_does_not_inherit_issues_or_suppress_current_review(self):
        self.prepare()
        with clock.at(day(4)):
            self.receipt(1,self.source(gaps=(None,None)),2,decision="confirm")
            self.apply(1)
            self.assertEqual(self.plan(revision="revision-4")["prior_issues"],{})
            self.receipt(2,self.plan(revision="revision-4"),1,primary="issue-1",decision="prepare")
            self.assertEqual(self.apply(2,revision="revision-4")["next_step"],"scope_example")
            cases.opt_out("org-3")
            self.assertRaises(ValueError,self.plan)
            self.assertTrue(buyer_field.report()["incomplete"])

    def test_cli_can_bind_a_fresh_review_template_without_confirming_it(self):
        self.prepare()
        with clock.at(day(4)):
            self.source()
            args=["reuse_field","plan","org-3","scope","revision-3","--source","work-1","--template","prep-1"]
            with patch.object(sys,"argv",args),redirect_stdout(StringIO()) as out:
                field.main()
            result=json.loads(out.getvalue())
            doc=cases.read(self.folder/"prep-1.json")
            self.assertEqual(doc["fingerprint"],field.gates.digest(result["candidate"]))
            self.assertFalse(doc["reviewed"])
            self.assertIsNone(doc["decision"])
            self.assertEqual(field.run("org-3")["entries"],0)
            self.assertFalse(result["sending_enabled"] or result["automatic_activation"])

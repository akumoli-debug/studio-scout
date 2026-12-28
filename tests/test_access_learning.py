"""Offline replays of the operator learning path. All data live in temporary roots or memory."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import run
from studio import access_learning as learn, cases, checkpoints as gates, clock, review
if __package__:
    from . import test_flow_cli as fixture
    from .test_authority import proof
else:
    import test_flow_cli as fixture
    from test_authority import proof


OFFER="code-and-art-v1"
BRIEF=dict(request_ref="brief-77",recipient="Fictional Lab",buyer_role="direct_licensee",
           use="evaluation",access="recipient_only",duration_days=180)
day=fixture.day


class OperatorReplay(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.folder=self.root/"cases"/"org-3"
        for context in (patch.object(gates,"ROOT",self.root/"cases"),patch("socket.socket.connect",side_effect=AssertionError),
                        patch("studio.connectors._http",side_effect=AssertionError),clock.at(day(105))):
            context.__enter__()
            self.addCleanup(context.__exit__,None,None,None)
        review.write(self.root/"brief.json",BRIEF)
        review.write(self.root/"queue.json",[dict(fixture.reviewed_candidate(),feedback_until=day(150))])

    def cli(self,offset,*args):
        with clock.at(day(offset)),patch.object(sys,"argv",["run.py",*map(str,args)]),redirect_stdout(StringIO()) as out:
            run.main()
        return json.loads(out.getvalue())

    def approve(self,offset,stage,n):
        pending=self.cli(offset,"checkpoint","org-3","--stage",stage)
        self.cli(offset,"checkpoint","org-3","--stage",stage,"--decision","approve","--reviewer",f"reviewer-{n}",
                 "--confirm",pending["fingerprint"],"--minutes",7)
        return pending["fingerprint"]

    def test_prospective_assignment_authority_quote_delivery_and_revocation(self):
        self.cli(0,"case","new","org-3","--from-queue",self.root/"queue.json","--row",1,"--channel","desk",
                 "--profile",OFFER,"--brief",self.root/"brief.json","--method","publisher","--approach","narrow")
        path=self.folder/"opportunity.json"
        r=cases.read(path)
        r["route"]["permission_ref"]="permission-3"
        review.write(path,r)
        self.approve(0,"outreach",1)
        self.assertEqual(self.cli(1,"lessons")["access_learning"]["states"],{"pending":1})
        r["terms"].update(contacted_on=day(1),manual_contact_ref="contact-3",replied_on=day(3),
                   qualified_quote_on=day(9),quote_ref="quote-3",commercial_ref="commercial-3",
                   entity_ref="entity-3",amount_minor=240000,currency="USD",pricing_model="fixed",
                   exclusivity="non_exclusive")
        with clock.at(day(8)):
            review.write(self.root/"authority.json",proof(r,role="mandate"))
        review.write(path,r)
        self.cli(10,"case","attach","org-3","--authority",self.root/"authority.json")
        self.cli(10,"case","sync","org-3")
        before=self.cli(10,"funnel")["summary"]["counts"]
        self.assertEqual((before["asserted_quotes"],before["quote"],before["verified_access"]),(1,0,0))
        self.approve(10,"terms",2)
        current=self.cli(11,"funnel")
        self.assertEqual(current["summary"]["counts"]["verified_access"],1)
        arm=current["access_learning"]["cohorts"][0]["arms"][0]
        self.assertEqual((arm["method"],arm["approach"]),("publisher","narrow"))
        self.assertEqual((arm["access"]["positive"],arm["accepted"]["pending"]),(1,1))
        self.assertFalse(current["feedback_events"])
        sample=self.root/"delivery"
        r=cases.read(path)
        r["schedule"]=fixture.imported_schedule(BRIEF,sample,profile=OFFER)
        r["outcome"].update(observed_on=day(64),signed_on=day(32),accepted_on=day(64),outcome_ref="outcome-3",
                           reason="accepted",legal_ref="legal-3",technical_ref="technical-3")
        review.write(path,r)
        self.cli(64,"verify-package","org-3","--path",sample,"--reviewer","reviewer-3","--minutes",20)
        self.assertEqual(self.cli(64,"lessons")["access_learning"]["cohorts"][0]["arms"][0]["accepted"]["positive"],0)
        fingerprint=self.approve(64,"final",4)
        actual=self.cli(65,"lessons")
        self.assertEqual(actual["access_learning"]["cohorts"][0]["arms"][0]["accepted"]["positive"],1)
        self.assertEqual(len(actual["feedback_events"]),1)
        self.assertNotIn("Fictional",json.dumps(actual["access_learning"]))
        expired=self.cli(151,"funnel")
        self.assertFalse(expired["access_learning"]["cohorts"] or expired["feedback_events"])
        self.assertEqual(expired["summary"]["counts"]["accepted"],1)
        self.cli(67,"checkpoint","org-3","--stage","final","--decision","revoke",
                 "--reviewer","reviewer-7","--confirm",fingerprint,"--minutes",3)
        revised=self.cli(67,"lessons")
        self.assertEqual(revised["access_learning"]["cohorts"][0]["arms"][0]["accepted"]["pending"],1)
        self.assertFalse(revised["feedback_events"])
        self.cli(68,"case","opt-out","org-3")
        self.assertFalse(self.cli(68,"lessons")["access_learning"]["cohorts"])
        self.assertFalse((self.root/"state").exists())

    def test_repeated_reviewed_blockers_reach_only_matching_channel_and_buyer(self):
        for n in range(3):
            group="org-"+str(n+1)
            page=f"https://studio{n}.example.org/business"
            row=dict(fixture.reviewed_candidate(),studio=f"Fixture Studio {n}",legal_entity=f"Fixture Company {n}",
                     domain=f"studio{n}.example.org",recipient_ref=f"route-{n+1}",source_contact=page,contact=page,
                     sources=[dict(url=page,label="Business page")],feedback_until=day(90))
            with clock.at(day(0)):
                cases.new(group,[row],1,channel="desk",method="desk",profile=OFFER,brief=BRIEF)
                file=gates.ROOT/group/"opportunity.json"
                record=cases.read(file)
                record["route"]["permission_ref"]="permission-"+str(n+1)
                review.write(file,record)
                cases.sync(group)
                pending=gates.checkpoint(group,stage="outreach")
                gates.checkpoint(group,stage="outreach",decision="approve",reviewer="reviewer-1",
                                 confirm=pending["fingerprint"],minutes=5)
            with clock.at(day(6)):
                record["terms"].update(contacted_on=day(1),manual_contact_ref="manual-3",replied_on=day(4))
                review.write(file,record)
                cases.attach(group,authority=proof(record,status="unverified",reason="split_rights",
                                                   review_ref=f"review-{n+11}"))
                cases.sync(group)
                pending=gates.checkpoint(group,stage="terms")
                gates.checkpoint(group,stage="terms",decision="approve",reviewer="reviewer-2",
                                 confirm=pending["fingerprint"],minutes=10)
        def plan():
            return self.cli(8,"channels","--input",self.root/"queue.json","--brief",self.root/"brief.json",
                            "--profile",OFFER)
        result=plan()
        self.assertEqual(set(result["current_checks"]),{"desk"})
        tasks=result["current_checks"]["desk"]
        self.assertEqual(tasks["checks"][0]["reason"],"split_rights")
        self.assertFalse(tasks["automatic_activation"])
        self.assertEqual(result["rows"][0]["channels"]["desk"]["operator_feedback"],tasks)
        self.assertNotIn("operator_feedback",result["rows"][0]["channels"]["direct"])
        self.assertFalse(result["rows"][0]["approved_for_contact"])
        review.write(self.root/"brief.json",dict(BRIEF,request_ref="brief-25"))
        self.assertFalse(plan()["current_checks"])
        review.write(self.root/"brief.json",BRIEF)
        self.cli(7,"case","opt-out","org-2")
        self.assertFalse(plan()["current_checks"])

    def test_review_form_prefills_only_known_bindings_and_stops_at_opt_out(self):
        self.cli(0,"case","new","org-3","--from-queue",self.root/"queue.json","--row",1,
                 "--profile",OFFER,"--brief",self.root/"brief.json","--method","direct")
        file=self.folder/"opportunity.json"
        r=cases.read(file)
        r["route"]["permission_ref"]="permission-3"
        review.write(file,r)
        result=self.cli(0,"case","authority-form","org-3")
        form=cases.read(result["path"])
        self.assertFalse(form["reviewed"])
        self.assertEqual(form["rights"],{"code":None,"art":None})
        self.assertEqual(form["buyer_scope"],BRIEF)
        self.assertEqual(form["permission_ref"],"permission-3")
        self.assertIsNone(form["status"])
        self.assertIsNone(cases.read(file)["authority"])
        self.cli(1,"case","opt-out","org-3")
        with self.assertRaisesRegex(ValueError,"suppressed"):
            self.cli(1,"case","authority-form","org-3")

    @staticmethod
    def groups():
        return [dict(channel="direct",offer=OFFER,scope="anonymous",on=day(when),method=method,
                     verified=int(method=="partner"),delivery=int(method=="partner"),blocker=None,approach="standard")
                for when in (0,30) for method in ("direct","partner") for _ in range(learn.MIN_ARM)]

    def test_improvement_requires_time_separated_evidence_with_no_unresolved_results(self):
        groups=self.groups()
        cohort=learn._cohort(groups)
        self.assertEqual([c["decision"] for c in cohort["comparisons"]],["propose_test"]*2)
        groups[-1]["delivery"]=None
        self.assertEqual([c["decision"] for c in learn._cohort(groups)["comparisons"]],["propose_test","wait"])
        groups[-1]["verified"]=None
        self.assertEqual([c["decision"] for c in learn._cohort(groups)["comparisons"]],["wait"]*2)
        self.assertTrue(all(c["decision"]=="wait" for c in learn._cohort(groups[:-1])["comparisons"]))
        self.assertTrue(all(c["decision"]=="wait" for c in learn._cohort(groups[:24])["comparisons"]))

    def test_reversed_later_results_stop_the_proposal_and_no_buyer_leakage(self):
        groups=self.groups()
        for row in groups[24:]:
            row["delivery"]=1-row["delivery"]
        cohort=learn._cohort(groups)
        self.assertEqual(cohort["comparisons"][1]["decision"],"inconclusive")
        self.assertFalse(learn.instructions(dict(cohorts=[cohort],incomplete=True),OFFER,BRIEF))
        with self.assertRaises(ValueError):
            learn.scope_id(OFFER,dict(BRIEF,use="training"))

    def test_unreviewed_examples_cannot_train_a_positive(self):
        item=dict(case=dict(namespace="simulation"),prospect=dict(namespace="operator"))
        self.assertIsNone(learn.event(item))
        item=dict(case=dict(namespace="operator"),prospect=dict(namespace="operator",synthetic=True))
        self.assertIsNone(learn.event(item))
        unchanged=deepcopy(item)
        self.assertIsNone(learn.event(item))
        self.assertEqual(item,unchanged)

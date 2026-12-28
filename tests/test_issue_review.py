"""Read-only lookup and scope proposals. No real records, services or contacts."""
from contextlib import redirect_stdout
from io import StringIO
from itertools import product
import json
import sys
import unittest
from unittest.mock import patch

from studio import buyer_field, cases, checkpoints as gates, clock, issue_review as agent
from studio import review, reuse_field, suppression

if __package__:
    from . import test_growth_workflow as workflow
else:
    import test_growth_workflow as workflow

day = workflow.day
GROUP = workflow.GROUP


class IssueReview(unittest.TestCase):
    setUp = workflow.GrowthWorkflow.setUp
    safe = workflow.GrowthWorkflow.safe
    begin = workflow.GrowthWorkflow.begin
    approve = workflow.GrowthWorkflow.approve
    scope = workflow.GrowthWorkflow.scope

    def prepare(self):
        for guard in (patch.object(gates,"ROOT",self.root/"cases"), clock.at(day(0))):
            guard.__enter__()
            self.addCleanup(guard.__exit__, None, None, None)
        self.row = dict(workflow.fixture.reviewed_candidate(), title_ref="title-3", route=None,
                        source_contact=None, contact=None, published_business_route=False, sources=[])
        self.queue = [self.row]
        self.form = dict(agent.lookup(self.queue, 1)["template"], reviewed=True, fit_confirmed=True,
                         reviewer="reviewer-1", first_source="source-1",
                         held=False, contacted=False, route=False, candidate=False, refused=False)
        self.alternate = dict(kind="seller_opt_in", title_ref="title-3", source_ref="source-2",
                              reviewer="reviewer-2", reviewed=True, allowed=True, withdrawn=False,
                              permission_ref="permission-2", valid_through=day(10))

    def cli(self, *args):
        with patch.object(sys,"argv",["issue_review",*map(str,args)]), redirect_stdout(StringIO()) as stream:
            agent.main()
        self.assertNotIn("Fixture", stream.getvalue())
        result = json.loads(stream.getvalue())
        self.safe(result)
        self.assertFalse(result["approved_for_contact"])
        return result

    def test_one_lookup_before_contact_with_explicit_flags_only(self):
        self.prepare()
        fields = ("held","contacted","route","candidate","refused")
        for states in product((True,False), repeat=len(fields)):
            self.assertEqual(agent.lookup_allowed(**dict(zip(fields,states))), not any(states))
        for key in fields:
            for value in (True, None, 0, "false"):
                decision = agent.lookup(self.queue, 1, dict(self.form, **{key:value}))
                self.assertEqual(decision["status"], "hold")
        self.assertEqual(agent.lookup(self.queue, 1, self.form)["status"], "inspect_local_index")
        self.assertRaises(ValueError, agent.lookup, self.queue, 1, dict(self.form, fit_confirmed=False))
        self.assertRaises(ValueError, agent.lookup, self.queue, 1, dict(self.form, namespace="simulation"))
        self.assertRaises(ValueError, agent.lookup, [dict(self.row,game="Different")], 1, self.form)
        for key in ("candidate","hold","contacted","permission_failed","route","opt_out","template"):
            self.assertEqual(agent.lookup([dict(self.row, **{key:True})], 1)["status"], "hold")

    def test_review_only_current_distinct_approved_source_and_matching_title(self):
        self.prepare()
        review.write(self.root/"queue.json", self.queue)
        for kind in ("mandate","seller_opt_in"):
            form = dict(self.form, alternate=dict(self.alternate, kind=kind))
            review.write(self.root/"route.json", form)
            answer = self.cli("lookup", self.root/"queue.json", "--row", 1, "--review", self.root/"route.json")
            self.assertEqual((answer["status"],answer["kind"]), ("manual_route_review",kind))
        for changes in (dict(title_ref="title-8"), dict(allowed=False), dict(source_ref="source-1"),
                        dict(withdrawn=True), dict(reviewer="reviewer-1"), dict(kind="public_page"),
                        dict(valid_through=day(-1)), dict(reviewed=1), dict(extra="unknown")):
            form = dict(self.form, alternate=dict(self.alternate, **changes))
            self.assertRaises(ValueError, agent.lookup, self.queue, 1, form)
        self.assertFalse(gates.ROOT.exists())

    def test_precontact_reconciles_aliases_prior_cases_and_suppression(self):
        self.prepare()
        other = dict(self.row, studio="A prior name", studio_aliases=[self.row["studio"]],
                     legal_entity="Earlier Fictional Ltd", recipient_ref="route-99", domain="earlier.example.org")
        self.assertEqual(agent.lookup([self.row,other], 1)["status"], "hold")
        cases.new("org-17", [other], 1)
        self.assertEqual(agent.lookup(self.queue, 1, self.form)["status"], "hold")
        with patch.object(gates, "ROOT", self.root/"withdrawal"/"cases"):
            suppression.register(other)
            self.assertEqual(agent.lookup(self.queue, 1, self.form)["status"], "hold")

    def field(self):
        self.prepare()
        self.file = self.begin("desk")
        reuse_field.enroll(GROUP, "reviewer-9", "study-2", verify_coverage=True)
        self.assertRaises(ValueError, agent.readback, GROUP, "revision-2")
        when = clock.at(day(4))
        when.__enter__()
        self.addCleanup(when.__exit__, None, None, None)
        row = cases.read(self.file)
        row["terms"].update(contacted_on=day(1), manual_contact_ref="contact-3", replied_on=day(3))
        review.write(self.file, row)
        cases.sync(GROUP)
        self.assertRaises(ValueError, agent.readback, GROUP, "revision-2")
        cases.attach(GROUP, authority=workflow.auth.proof(row))
        def observation(n, topic):
            return dict(source_ref=f"source-{n}", reviewer=f"reviewer-{n}", topic=topic, reviewed=True)
        template = self.cli("scope", GROUP, "revision-2")["template"]
        return dict(template, reviewer="reviewer-9", reviewed=True, fit_confirmed=True,
                    original=observation(3,"isolation"), first=observation(4,"timing"), second=observation(5,"timing"))

    def test_only_distinct_matching_readbacks_correct_an_open_case(self):
        form = self.field()
        previous = cases.read(self.file)
        review.write(self.root/"review.json", form)
        decision = self.cli("scope", GROUP, "revision-2", "--review", self.root/"review.json")
        self.assertEqual(decision["topic"], "timing")
        self.assertTrue(decision["corrected"])
        for changes in (dict(first=None), dict(second=None), dict(second=dict(form["second"], topic="security")),
                        dict(second=dict(form["second"], source_ref="source-4")),
                        dict(second=dict(form["second"], reviewer="reviewer-4"))):
            result = agent.readback(GROUP, "revision-2", dict(form, **changes))
            self.assertEqual(result["topic"], "isolation")
            self.assertFalse(result["corrected"])
        self.assertRaises(ValueError, agent.scope_topic, "isolation", "security", "other")
        self.assertEqual(previous, cases.read(self.file))
        self.assertEqual(gates.observation(GROUP)["approved"], ["outreach"])
        self.assertFalse((self.file.parent/"buyer_scope.json").exists())

    def test_no_replay_after_revision_change_closed_scope_or_veto(self):
        form = self.field()
        self.assertRaises(ValueError, agent.readback, GROUP, "revision-7", form)
        self.assertRaises(ValueError, agent.readback, GROUP, "revision-2", dict(form, fit_confirmed=False))
        self.assertRaises(ValueError, agent.readback, GROUP, "revision-2", dict(form, reviewed=False))
        buyer_field.record(GROUP, "concern", "budget", "reviewer-9", "buyer-2")
        self.assertRaises(ValueError, agent.readback, GROUP, "revision-2", form)
        with clock.at(day(7)):
            cases.attach(GROUP, studio_register=self.scope(GROUP, True))
            self.assertRaises(ValueError, agent.readback, GROUP, "revision-2")
            cases.opt_out(GROUP)
            self.assertRaises(ValueError, agent.readback, GROUP, "revision-2")

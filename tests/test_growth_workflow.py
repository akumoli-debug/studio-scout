"""Cross-agent acceptance tests. Every case, call, file and decision is invented."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from studio import access_learning, authority, buyer_field, buyer_tasks, cases, channels, issue_review
from studio import checkpoints as gates, clock, coach, flow_cli, funnel, offers, pipeline, review, reuse_field
from studio.agents import approach
from studio import growth_review

if __package__:
    from . import test_authority as auth, test_case_routes as routes, test_flow_cli as fixture
else:
    import test_authority as auth, test_case_routes as routes, test_flow_cli as fixture

day = fixture.day
# This fixture ID exercises the registered full arm with the actual allocator.
GROUP = "org-5"


class GrowthWorkflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for target in ("socket.socket.connect", "socket.getaddrinfo", "studio.connectors._http",
                       "studio.connectors.clay_push", "studio.discovery.live", "studio.coach.local_model",
                       "subprocess.run"):
            block = patch(target, side_effect=AssertionError("Offline rehearsal only"))
            block.start()
            self.addCleanup(block.stop)
        self.brief = dict(request_ref="request-3", recipient="Fictional Lab", buyer_role="direct_licensee",
                          use="evaluation", access="recipient_only", duration_days=180)
        calls = []
        for n, (source, motion, objection, topic) in enumerate((
                ("chorus", "growth", "The budget is too low.", "budget"),
                ("gong", "publisher", "We cannot isolate this.", "isolation")), 1):
            filename = f"transcript-{n}.txt"
            (self.root/filename).write_text("p: "+objection+"\nr: Understood.", encoding="utf-8")
            calls.append(dict(id=f"anonymous-{n}", file=filename, motion=motion, source=source,
                              company=f"org-{n}", consent=True, redacted=True, suppressed=False,
                              speakers={"p": "prospect", "r": "rep"},
                              feedback=dict(topic=topic, strategy="ask", result="blocked", stage="open",
                                            wave="initial", reviewed=True)))
        review.write(self.root/"calls.json", dict(namespace="operator", calls=calls))
        self.snapshot = coach.analyze(self.root/"calls.json", "rules")
        self.assertEqual({e["topic"] for e in self.snapshot["evidence"]}, {"budget", "isolation"})

    def safe(self, result):
        for key, expected in cases.SAFE.items():
            self.assertIs(result[key], expected, key)

    def approve(self, group, stage, reviewer):
        pending = gates.checkpoint(group, stage=stage)
        self.assertEqual(pending["status"], "pending")
        self.assertFalse(pending["sending_enabled"] or pending["purchase_enabled"])
        result = gates.checkpoint(group, stage=stage, decision="approve", reviewer=reviewer, minutes=5,
                                  confirm=pending["fingerprint"])
        self.assertEqual(result["status"], "approve")
        return pending["fingerprint"]

    def scope(self, group, confirmed=False):
        scope = fixture.imported_scope(confirmed)
        scope["records"][0]["group"] = group
        return scope

    def begin(self, channel, group=GROUP, **overrides):
        prospect = dict(fixture.reviewed_candidate(), feedback_until=day(365))
        if channel in cases.INVITED:
            prospect.update(published_business_route=False, contact=None, source_contact=None, sources=[])
        prospect.update(overrides)
        queue = pipeline.scout([prospect], profile=offers.STUDIO_SCOPE)
        plan = channels.plan(queue, offers.STUDIO_SCOPE, self.snapshot)
        self.assertFalse(plan["rows"][0]["approved_for_contact"])
        task = plan["rows"][0]["channels"][channel]
        self.assertIsNotNone(task["targeting"]["coach_preview"])
        self.assertEqual(task["coach"]["focus"], "budget")
        self.assertEqual(task["coach"]["obstacle"], "isolation")
        self.assertIsNotNone(task["evidence"]["support"])
        self.assertIn("commercial", task)
        self.assertIn("technical", task)
        self.assertEqual(task["approach"]["question"], approach.LIMITED["budget"])
        ref = routes.referral() if channel == "freelancer" else None
        if ref:
            ref["records"][0]["group"] = group
        method = (channel if channel in authority.METHODS else "archive" if channel == "wind_down"
                  else "partner" if channel in channels.PARTNERS else "inbound")
        cases.new(group, queue, 1, channel=channel, method=method, approach="narrow",
                  brief=self.brief, studio_register=self.scope(group), coach=self.snapshot, referrals=ref)
        file = gates.ROOT/group/"opportunity.json"
        record = cases.read(file)
        self.assertNotIn("evidence", record["coach"])
        self.assertNotIn("We cannot isolate this.", json.dumps(record))
        for key, value in record["route"].items():
            if value is None:
                record["route"][key] = True if key == "partner_opt_in" else key+"-3"
        review.write(file, record)
        cases.sync(group)
        self.approve(group, "outreach", "reviewer-1")
        packet = cases.read(file.parent/"preview.json")
        self.assertEqual(packet["agent_plan"]["approach"]["channel"], channel)
        self.assertIn(approach.LIMITED["budget"], packet["body"])
        self.assertFalse(packet["sending_enabled"])
        self.safe(buyer_field.record(group, "assign", "paired", "reviewer-9", "buyer-1"))
        cases.minutes(group, "screen", 3)
        return file

    def prepare(self, stage, number, issues, expected):
        """Use the prefilled form, log effort once and independently attest actual use."""
        path = gates.ROOT/GROUP
        source = None
        if issues:
            source = f"work-{number}"
            owner = reuse_field.run(GROUP, stage, "revision-2", worksheet=source)["template"]
            owner.update(reviewed=True, reviewer="reviewer-5", primary=f"issue-{number}",
                         evidence={k:f"evidence-{number}{j}" for j,k in enumerate(owner["evidence"], 1)},
                         questions=dict(zip(owner["questions"], issues, strict=True)))
            review.write(path/(source+".json"), owner)
            self.assertRaises(ValueError, reuse_field.run, GROUP, stage, "revision-3", source=source)
        step = reuse_field.run(GROUP, stage, "revision-2", template=f"prep-{number}", source=source)
        self.assertEqual(step["status"], "review_coverage")
        for phase in range(1 + int(expected is not None)):
            ref = f"prep-{number+phase}"
            form = cases.read(path/(ref+".json"))
            self.assertFalse(form["reviewed"])
            form.update(reviewed=True, reviewer="reviewer-6", fit_confirmed=True,
                        source_ref=f"work-{number+phase}")
            if phase == 0:
                form.update(primary=f"issue-{number}", decision="confirm" if issues else "prepare")
            if stage == "quote":
                form["scope_confirmed"] = True
            review.write(path/(ref+".json"), form)
            # The independent check receipt also includes the owner's three minutes.
            log = cases.minutes(GROUP, step["activity_task"], 5 if issues and phase==0 else 2)
            step = reuse_field.run(GROUP, stage, "revision-2", receipt=ref, line=log["line"])
            self.safe(step)
            if phase == 0 and expected:
                self.assertEqual(step["next_step"], expected)
                step = reuse_field.run(GROUP, stage, "revision-2", template=f"prep-{number+1}")
        self.assertEqual(step["status"], "completed" if expected else "reuse")
        self.assertIsNone(step["next_step"])
        self.safe(buyer_field.record(GROUP, stage, "used", "reviewer-7", f"buyer-{number+2}"))

    def cycle(self, channel):
        with clock.at(day(0)):
            file = self.begin(channel)
            self.assertEqual(buyer_field.report()["cohorts"][0]["arm"], buyer_tasks.FULL)
            self.safe(reuse_field.enroll(GROUP, "reviewer-9", "study-2", verify_coverage=True))
            buyer_field.record(GROUP, "concern", "budget", "reviewer-9", "buyer-2")
        with clock.at(day(4)):
            row = cases.read(file)
            row["terms"].update(contacted_on=day(1), manual_contact_ref="contact-3", replied_on=day(3))
            review.write(file, row)
            cases.sync(GROUP)
            self.assertRaises(ValueError, reuse_field.run, GROUP, "scope", "revision-2")
            cases.attach(GROUP, authority=auth.proof(row))
            proposal = issue_review.readback(GROUP, "revision-2")["template"]
            proposal.update(reviewed=True, reviewer="reviewer-6", fit_confirmed=True)
            for i,(key,topic) in enumerate((("original","isolation"),("first","timing"),("second","timing")), 1):
                proposal[key] = dict(reviewed=True, source_ref=f"source-{i}", reviewer=f"reviewer-{i}", topic=topic)
            choice = issue_review.readback(GROUP, "revision-2", proposal)
            self.assertEqual(choice["topic"], "timing")
            self.safe(choice)
            cases.minutes(GROUP, "discussion", 2)
            # The first question repeats the primary. Select the second only.
            self.prepare("scope", 1, ["issue-1", "issue-2"], "scope_fixture")
            self.assertRaises(ValueError, issue_review.readback, GROUP, "revision-2", proposal)
            self.assertRaises(ValueError, reuse_field.run, GROUP, "quote", "revision-2")
        with clock.at(day(7)):
            cases.attach(GROUP, studio_register=self.scope(GROUP, True))
            self.prepare("quote", 3, None, "quote_totals")
        with clock.at(day(10)):
            row = cases.read(file)
            row["terms"].update(qualified_quote_on=day(9), quote_ref="quote-3", entity_ref="entity-3",
                                amount_minor=10000, currency="USD", pricing_model="fixed",
                                exclusivity="non_exclusive")
            review.write(file, row)
            cases.sync(GROUP)
            self.assertRaises(ValueError, reuse_field.run, GROUP, "buyer", "revision-2")
            self.approve(GROUP, "terms", "reviewer-2")
            # Both optional questions concern earlier work. Stop after the lookup.
            self.prepare("buyer", 5, ["issue-3", "issue-2"], None)
            self.assertEqual(reuse_field.run(GROUP)["logged_minutes"], 16)
            self.assertFalse(gates.observation(GROUP)["credited"])
        with clock.at(day(123)):
            directory = file.parent.parent.parent/"delivery"
            schedule = fixture.imported_schedule(self.brief, directory)
            row = cases.read(file)
            row["schedule"] = schedule
            row["outcome"].update(signed_on=day(44), observed_on=day(123), accepted_on=day(123),
                                  reason="accepted", technical_ref="technical-3", legal_ref="legal-3",
                                  outcome_ref="decision-3")
            review.write(file, row)
            cases.sync(GROUP)
            self.assertRaises(ValueError, gates.checkpoint, GROUP, stage="final")
            self.assertRaises(ValueError, gates.verify_package, GROUP, directory, "reviewer-2")
            receipt = gates.verify_package(GROUP, directory, "reviewer-3")
            cases.minutes(GROUP, "verification", 6)
            self.assertEqual(receipt["evidence_level"], "hashed")
            self.assertFalse(funnel.report()["feedback_events"])
            self.approve(GROUP, "final", "reviewer-4")
        with clock.at(day(365)):
            flow = funnel.report()
            self.safe(flow)
            self.assertEqual(flow["problems"], [])
            self.assertEqual(flow["windows"]["60"]["counts"]["accepted"], 0)
            self.assertEqual(flow["windows"]["180"]["counts"]["accepted"], 1)
            self.assertEqual(flow["by"]["channel"][channel]["counts"]["verified_access"], 1)
            self.assertEqual(flow["summary"]["logged_minutes"], 42)
            self.assertEqual([event["y"] for event in flow["feedback_events"]], [1])
            data = buyer_field.report()
            self.safe(data)
            self.assertFalse(data["incomplete"])
            row = data["cohorts"][0]
            self.assertEqual(row["reuse_study"], "verified-v1/study-2")
            counts = row["counts"]
            for key in ("quoted", "signed", "accepted", "used_scope", "used_quote", "used_buyer",
                        "gap_tasks_proposed", "gap_tasks_completed"):
                self.assertEqual(counts[key], 1, key)
            self.assertEqual(counts["coverage_checks"], 3)
            self.assertEqual(counts["confirmed_matches"], 2)
            self.assertEqual(counts["primary_required"], 1)
            self.assertEqual(counts["shared_blockers_skipped"], 3)
            self.assertEqual(counts["prior_work_reused"], 2)
            self.assertEqual(counts["confirmation_minutes"], 10)
            self.assertEqual(counts["preparation_minutes"], 16)
            self.assertEqual(counts["logged_minutes"], flow["summary"]["logged_minutes"])
            self.assertEqual(row["logged_hours_per_acceptance"], 42/60)
            handoff=growth_review.report()
            self.safe(handoff)
            self.assertEqual(handoff["status"],"review_only")
            self.assertEqual(handoff["all_time"]["counts"]["accepted"],1)
            self.assertEqual(handoff["cohorts"][0]["shared_blockers_skipped"],3)
            self.assertEqual(handoff["cohorts"][0]["gap_receipts_to_reconcile"],0)
            self.assertEqual(handoff["cohorts"][0]["other_logged_minutes"],26)
            self.assertNotIn(GROUP,json.dumps(handoff))
            self.assertNotIn("example.org",json.dumps(handoff))
            # A previously approved packet cannot survive a changed file.
            (directory/"code.fixture").write_bytes(b"changed inert fixture")
            self.assertFalse(funnel.report()["feedback_events"])
            self.assertTrue(buyer_field.report()["incomplete"])
            self.assertEqual(growth_review.report()["status"],"reconcile")
            self.assertNotIn("cohorts",growth_review.report())
            cases.opt_out(GROUP)
            self.assertRaises(ValueError, cases.new, "org-100", [fixture.reviewed_candidate()], 1, channel="desk")
            self.assertRaises(ValueError, reuse_field.run, GROUP)
            self.assertFalse(funnel.report()["feedback_events"])

    def test_tracked_acquisition_and_retraction_across_every_channel(self):
        self.assertEqual(len(channels.CHANNELS), 15)
        for channel in channels.CHANNELS:
            with self.subTest(channel=channel), patch.object(gates, "ROOT", self.root/channel/"cases"):
                self.cycle(channel)

    def test_review_separates_absent_data_bad_logs_and_invented_metrics(self):
        with patch.object(gates,"ROOT",self.root/"empty"/"cases"):
            self.assertEqual(growth_review.report()["status"],"no_cases")
            with patch.object(funnel,"report",return_value={"namespace":"simulation"}):
                self.assertEqual(growth_review.report()["status"],"reconcile")
            with patch.object(buyer_field,"report",side_effect=ValueError("fixture")):
                self.assertEqual(growth_review.report()["status"],"reconcile")
            with self.assertRaises(ValueError):
                growth_review._preparation(dict(counts=dict(logged_minutes=2,preparation_minutes=3)))

    def test_wrong_holder_checks_feed_only_matching_route_and_brief(self):
        with patch.object(gates, "ROOT", self.root/"negative"/"cases"):
            for i in range(1, 4):
                group = f"org-{i}"
                domain = f"fixture{i}.example.org"
                page = f"https://{domain}/business"
                with clock.at(day(0)):
                    file = self.begin("desk", group, studio=f"Fictional Studio {i}",
                                      legal_entity=f"Fictional Studio {i} Ltd", recipient_ref=f"route-{i}",
                                      domain=domain, source_contact=page, contact=page,
                                      sources=[dict(label="Business contact page", url=page)])
                with clock.at(day(4)):
                    row = cases.read(file)
                    row["terms"].update(contacted_on=day(1), manual_contact_ref="contact-3", replied_on=day(3))
                    review.write(file, row)
                    cases.attach(group, authority=auth.proof(row, status="unverified"))
                    cases.sync(group)
                    self.approve(group, "terms", "reviewer-2")
                    row = cases.read(file)
                    row["outcome"].update(reason="authority", observed_on=day(4), outcome_ref="decision-3")
                    review.write(file, row)
                    cases.sync(group)
                    self.approve(group, "final", "reviewer-4")
            with clock.at(day(5)):
                result = funnel.report()
                self.assertFalse(result["problems"])
                self.assertEqual(result["summary"]["counts"]["accepted"], 0)
                self.assertEqual(result["summary"]["counts"]["blocked"], 3)
                self.assertIsNone(result["summary"]["logged_hours_per_accepted"])
                self.assertFalse(result["feedback_events"])
                learn = result["access_learning"]
                self.safe(learn)
                actions = access_learning.instructions(learn, offers.STUDIO_SCOPE, self.brief)
                self.assertEqual(set(actions), {"desk"})
                self.assertEqual(actions["desk"]["checks"][0]["reason"], "wrong_holder")
                self.assertEqual(actions["desk"]["checks"][0]["agent"], "targeting")
                self.assertEqual(growth_review.report()["route_checks"][0]["reason"],"wrong_holder")
                self.assertFalse(access_learning.instructions(learn, offers.STUDIO_SCOPE,
                                                              dict(self.brief, request_ref="request-90")))
                # Feed the next route comparison through the actual CLI handler.
                options = SimpleNamespace(action="channels", input=self.root/"new.json", profile=offers.STUDIO_SCOPE,
                                          coach_report=self.root/"coach.json", brief=self.root/"brief.json", out=None)
                review.write(options.brief, self.brief)
                review.write(options.input, [fixture.reviewed_candidate()])
                review.write(options.coach_report, self.snapshot)
                next_plan = flow_cli.execute(options)
                self.assertEqual(next_plan["current_checks"], actions)
                first = next_plan["rows"][0]
                self.assertFalse(first["approved_for_contact"])
                for key, plan in first["channels"].items():
                    self.assertEqual(plan.get("operator_feedback"), actions.get(key))
                cases.opt_out("org-3")
                self.assertFalse(flow_cli.execute(options)["current_checks"])
                self.assertFalse((self.root/"state").exists())

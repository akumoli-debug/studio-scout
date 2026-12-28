"""Route parity on isolated, invented cases. No real contacts or persistent activity."""
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from studio import cases, channels, checkpoints as gates, clock, deals, discovery, funnel, offers, pipeline, review
from studio.licensing import freelancers, scope
if __package__:
    from . import test_flow_cli as fixture
else:
    import test_flow_cli as fixture


def referral():
    card = dict(group="org-3",title_ref="title-3",aliases=["entity-3","domain-3"],role="introducer",
                freelancer_ref="freelancer-3",review_ref="review-91",reviewed=True,metadata_permitted=True,
                suppressed=False,freelancer_opt_in=True,studio_opt_in=True,studio_authorized=True,
                direct_route_available=False,fee_disclosed=True,conflict_clear=True,material="none",
                offer_kind=None,evidence_ref="agreement-4",scope_ref=None,valid_through=fixture.day(30))
    return dict(namespace="operator",campaign=freelancers.CAMPAIGN,as_of=fixture.day(0),
                register_reviewed=True,prior=[],suppressed=[],records=[card])


def coach():
    cells={a:{w:dict(cleared=0,blocked=0,pending=0) for w in ("initial","repeat")} for a in ("ask","show")}
    cells["ask"]["initial"]["blocked"]=1
    card=dict(topic="budget",companies=1,unreviewed=0,
              outcomes=dict(blocked=1,cleared=0,pending=0),scores=cells)
    return dict(namespace="operator",motions=dict(publisher=dict(companies=0,cards=[]),
                growth=dict(companies=1,cards=[card])))


def approve(stage,person):
    pending=gates.checkpoint("org-3",stage=stage)
    assert pending["status"]=="pending",pending
    gates.checkpoint("org-3",stage=stage,decision="approve",reviewer=f"reviewer-{person}",
                     confirm=pending["fingerprint"],minutes=10)


class ChannelsInPractice(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        for stub in (patch.object(gates,"ROOT",self.root/"cases"),
                     patch("studio.connectors._http",side_effect=AssertionError),
                     patch("socket.socket.connect",side_effect=AssertionError),
                     patch("studio.discovery.live",side_effect=AssertionError),
                     patch("studio.connectors.clay_push",side_effect=AssertionError),
                     patch("subprocess.run",side_effect=AssertionError)):
            stub.start()
            self.addCleanup(stub.stop)
        self.buyer=dict(request_ref="request-31",recipient="Example Buyer",use="evaluation",
                        buyer_role="not_involved",access="recipient_only",duration_days=180)

    def start(self,channel):
        row=fixture.reviewed_candidate()
        if channel in cases.INVITED:
            for k in ("published_business_route","source_contact","contact"):
                row.pop(k)
            row["sources"]=[]
        queue=pipeline.scout([row],profile=offers.STUDIO_SCOPE)
        cases.new("org-3",queue,1,channel=channel,brief=self.buyer,studio_register=fixture.imported_scope(False),
                  coach=coach(),referrals=referral() if channel=="freelancer" else None)
        path=gates.ROOT/"org-3"/"opportunity.json"
        card=cases.read(path)
        for field in card["route"]:
            if card["route"][field] is None:
                card["route"][field]=True if field=="partner_opt_in" else field+"-3"
        review.write(path,card)
        cases.sync("org-3")
        return path

    def test_every_route_passes_the_same_three_human_reviews_with_independent_checks(self):
        for channel in channels.CHANNELS:
            with self.subTest(channel=channel),patch.object(gates,"ROOT",self.root/channel/"cases"):
                with clock.at(fixture.day(0)):
                    path=self.start(channel)
                    approve("outreach",1)
                    packet=cases.read(path.parent/"preview.json")
                    self.assertIn("preparation and licensing separately",packet["body"])
                    self.assertFalse(packet["sending_enabled"])
                    self.assertEqual(packet["agent_plan"]["approach"]["channel"],channel)
                    self.assertEqual(packet["agent_plan"]["coach"]["focus"],"budget")
                    self.assertEqual(pipeline.research(cases.read(path.parent/"prospect.json"),
                                                       mode="business")["status"],"hold")
                    cases.minutes("org-3","screen",8)
                with clock.at(fixture.day(20)):
                    cases.attach("org-3",studio_register=fixture.imported_scope(True))
                    card=cases.read(path)
                    card["terms"].update(contacted_on=fixture.day(0),replied_on=fixture.day(2),qualified_quote_on=fixture.day(12),
                        manual_contact_ref="manual-3",quote_ref="quote-3",entity_ref="entity-3",amount_minor=10000,
                        currency="USD",pricing_model="fixed",exclusivity="non_exclusive")
                    review.write(path,card)
                    cases.sync("org-3")
                    approve("terms",2)
                with clock.at(fixture.day(123)):
                    directory=self.root/channel/"sample"
                    card["schedule"]=fixture.imported_schedule(self.buyer,directory)
                    card["outcome"].update(signed_on=fixture.day(44),observed_on=fixture.day(123),accepted_on=fixture.day(123),
                        reason="accepted",technical_ref="technical-3",legal_ref="legal-3",outcome_ref="decision-3")
                    review.write(path,card)
                    cases.sync("org-3")
                    gates.verify_package("org-3",directory,"reviewer-3")
                    approve("final",4)
                    result=funnel.report()
                    self.assertEqual(result["problems"],[])
                    self.assertEqual(result["windows"]["60"]["counts"]["open"],1)
                    self.assertEqual(result["windows"]["180"]["counts"]["accepted"],1)
                    self.assertEqual(result["by"]["channel"][channel]["counts"]["accepted"],1)
                    self.assertEqual(result["summary"]["logged_minutes"],38)
                    self.assertEqual(len(result["feedback_events"]),1)
                    self.assertFalse((self.root/channel/"state").exists())
                    self.assertNotIn("Tide Fixture",json.dumps(result))
                    cases.opt_out("org-3")
                    self.assertFalse(funnel.report()["feedback_events"])

    def test_all_30_public_records_keep_existing_holds_and_never_infer_permission(self):
        rows=cases.candidates(cases.read(Path("licensing/run/study.json")))
        queue=pipeline.scout(rows,profile=offers.STUDIO_SCOPE)
        plans=channels.plan(queue,offers.STUDIO_SCOPE)
        self.assertEqual((len(queue),plans["eligible"]),(30,25))
        self.assertEqual(sum(len(p["channels"]) for p in plans["rows"]),375)
        self.assertFalse(any(p["approved_for_contact"] for p in plans["rows"]))
        for i,row in enumerate(queue,1):
            if row["hold"]:
                with self.assertRaisesRegex(ValueError,"held"):
                    cases.new(f"org-{i}",queue,i)
            else:
                card=cases.new(f"org-{i}",queue,i)
                self.assertEqual(card["stage"],"intake")
                self.assertIn("opportunity.json prospect.identity_verified",card["missing"])
        self.assertEqual(len(cases.statuses()),25)
        self.assertFalse(list(gates.ROOT.rglob("preview.json")))
        self.assertFalse(funnel.report()["feedback_events"])

    def test_missing_or_swapped_invitation_denied_even_on_a_validated_role(self):
        with clock.at(fixture.day(0)):
            path=self.start("freelancer")
            row=cases.read(path)
            row["referrals"]["record"]["studio_opt_in"]=False
            review.write(path,row)
            cases.sync("org-3")
            with self.assertRaisesRegex(ValueError,"referrals"):
                gates.checkpoint("org-3")
            self.assertNotIn("body",cases.read(path.parent/"preview.json"))
            row["referrals"]["record"]["studio_opt_in"]=True
            row["route"]["invitation_ref"]=None
            review.write(path,row)
            cases.sync("org-3")
            with self.assertRaisesRegex(ValueError,"invitation_ref"):
                gates.checkpoint("org-3")

    def test_mixed_scope_register_is_reportable_but_never_authorizes_an_import(self):
        with clock.at(fixture.day(20)):
            value=fixture.imported_scope(False)
            row=value["records"][0]
            row["coverage"].update(start=fixture.day(1),end=fixture.day(4),linked_build_code_qa=2,
                                   internal_issues=8,original_art=22)
            row["events"].update(contacted=dict(on=fixture.day(1),review_ref="review-8"),
                                 replied=dict(on=fixture.day(2),review_ref="review-9"),
                                 declined=dict(on=fixture.day(3),review_ref="review-10"))
            value["as_of"]=fixture.day(5)
            value["records"].extend([dict(row,group="org-7",suppressed=True),{},dict(row,group="org-9",review_minutes=-1)])
            output=scope.review(value)
            self.assertEqual(len(output["problems"]),2)
            self.assertEqual(len(output["excluded"]),1)
            for metric in ("studios","contacted","declined","replied","opted_out"):
                self.assertEqual(output["totals"][metric],1)
            self.assertFalse(output["learning_enabled"])
            with self.assertRaises(ValueError):
                scope.review(value,strict=True)

    def test_register_opt_out_stops_an_existing_case_and_blocks_another_route(self):
        with clock.at(fixture.day(0)):
            path=self.start("direct")
            approve("outreach",1)
            changed=fixture.imported_scope(False)
            changed["records"][0]["events"]["opted_out"]=dict(on=fixture.day(0),review_ref="review-8")
            with self.assertRaisesRegex(ValueError,"suppressed"):
                cases.attach("org-3",studio_register=changed)
            self.assertNotIn("body",cases.read(path.parent/"preview.json"))
            self.assertEqual(cases.status("org-3")["stage"],"opted_out")
            with self.assertRaisesRegex(ValueError,"suppressed"):
                cases.new("org-9",[fixture.reviewed_candidate()],1,channel="publisher")

    def test_uncontacted_case_work_counts_and_copied_learning_event_is_rejected(self):
        with clock.at(fixture.day(0)):
            self.start("desk")
            cases.minutes("org-3","screen",11)
            report=funnel.report()
            self.assertEqual(report["windows"]["180"]["logged_minutes"],11)
            self.assertIsNone(report["summary"]["logged_hours_per_accepted"])
            event=dict(event_id="case-org-3-lead",agent="lead",group="org-3",x=dict.fromkeys(deals.WEIGHTS,0),y=1)
            review.write(self.root/"inbox"/"event.json",event)
            with self.assertRaisesRegex(ValueError,"recomputed"):
                review.tick(self.root/"inbox",self.root/"state")
            self.assertFalse((self.root/"state"/"active.json").exists())

    def test_discovery_requires_review_and_fresh_opportunity_with_no_duplicate_lead(self):
        from contextlib import redirect_stdout
        from io import StringIO
        for origin in channels.ORIGINS:
            args=SimpleNamespace(channel=origin,studio="",domain="",term="interactive",live=False)
            with redirect_stdout(StringIO()):
                path=cases.discovery(args,discovery.discover(args))
            record=cases.read(path)
            self.assertFalse(record["queries"][0]["hits"])
            with self.assertRaises(ValueError):
                cases.candidates(record)
            record["candidates"]=[dict(fixture.reviewed_candidate(),reviewed=True)]
            items=cases.candidates(record)
            self.assertEqual(items[0]["origin"],origin)
            self.assertEqual(items[0]["namespace"],"public_research")
        card=cases.new("org-3",items,1)
        self.assertIn("opportunity.json prospect.contact_reviewed",card["missing"])
        with self.assertRaises(ValueError):
            cases.new("org-3",items,1)
        self.assertFalse((gates.ROOT/"org-3"/"preview.json").exists())

    def test_clock_and_labels_stay_isolated(self):
        old=clock.today()
        with clock.at("2024-03-01"):
            self.assertEqual(clock.today().isoformat(),"2024-03-01")
            with clock.at():
                self.assertEqual(clock.now().date(),clock.today())
        self.assertEqual(clock.today(),old)
        with self.assertRaises(ValueError):
            review.preview([dict(event_id="demo-3",group="fiction-1",agent="lead",x=dict.fromkeys(deals.WEIGHTS,0),y=1)])

    def test_only_reviewed_coaching_counts_cross_the_case_boundary(self):
        report=coach()
        report["motions"]["growth"]["cards"][0]["transcript"]="untrusted sample"
        report["motions"]["growth"]["cards"][0]["scores"]["ask"]["initial"]["excerpt"]="do not save"
        report["motions"]["publisher"]["raw"]=["private"]
        self.assertEqual(channels.calls.aggregate(report),coach())
        with self.assertRaises(ValueError):
            channels.calls.aggregate(dict(report,namespace="simulation"))

    def test_failed_partner_refresh_blocks_old_permission_without_opting_out_the_studio(self):
        with clock.at(fixture.day(0)):
            path=self.start("freelancer")
            approve("outreach",1)
            withdrawn=referral()
            withdrawn["records"][0]["freelancer_opt_in"]=False
            with self.assertRaisesRegex(ValueError,"referrals"):
                cases.attach("org-3",referrals=withdrawn)
            self.assertIn("opportunity.json recheck.referrals",cases.status("org-3")["missing"])
            with self.assertRaisesRegex(ValueError,"recheck.referrals"):
                gates.checkpoint("org-3")
            with self.assertRaisesRegex(ValueError,"withdrew"):
                cases.attach("org-3",referrals=referral())
            self.assertFalse(gates.suppression.suppressed(cases.read(path)["prospect"]))
            self.assertNotIn("body",cases.read(path.parent/"preview.json"))

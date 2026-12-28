"""Full CLI handoff on invented records inside a disposable case root, with no external actions."""
from contextlib import redirect_stdout
from datetime import date, timedelta
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import run
from studio import checkpoints as gates, clock, deals, offers, review
from studio.licensing import scope


def day(offset):
    return (date(2026, 1, 5) + timedelta(days=offset)).isoformat()


def reviewed_candidate():
    page = "https://tide.example.org/business"
    return dict(namespace="operator", studio="Tide Fixture", game="Clockwork Port",
                legal_entity="Tide Fixture Ltd", domain="tide.example.org", route="Licensing page",
                source_contact=page, contact=page, sources=[dict(label="Business contact page", url=page)],
                recipient_ref="route-3", do_not_contact=False, suppressed=False, identity_verified=True,
                contact_reviewed=True, sources_permitted=True, reviewed_on=day(0),
                published_business_route=True, evidence_tier="C")


def imported_scope(confirmed):
    record = dict(group="org-3", title_ref="title-3", review_ref="review-3", reviewed=True,
                  metadata_permitted=True, suppressed=False,
                  fit=dict(team_size=47, **dict.fromkeys(scope.REQUIRED,True), **dict.fromkeys(scope.EXCLUSIONS,False)),
                  coverage=dict.fromkeys(("start","end",*scope.COUNTS)),
                  events=dict(scope_confirmed=dict(on=day(6),review_ref="review-4")) if confirmed else {},
                  review_minutes=20, costs_usd_cents=dict.fromkeys(scope.COSTS,100))
    return dict(namespace="operator", campaign=scope.CAMPAIGN, as_of=day(6 if confirmed else 0),records=[record])


def imported_schedule(brief,delivery,profile=offers.STUDIO_SCOPE):
    # No executable files, real client data or commercial commitments are involved.
    manifest = deals.sample_manifest(reviewed_candidate())
    manifest.update(simulation=False, buyer_scope=brief, recipient=brief["recipient"],
                    agreement_id="agreement-3", privacy_review=dict(approved=True, redaction_ref="privacy-3",
                                                                    lawful_basis_ref="basis-3"))
    template = manifest["files"][0]
    manifest["files"] = []
    delivery.mkdir()
    for kind in offers.load(profile)["required_kinds"]:
        content = ("inert fictional " + kind).encode()
        name = kind + ".fixture"
        (delivery/name).write_bytes(content)
        manifest["files"].append(dict(template, kind=kind, id="item-"+kind, path=name, revision="release-2",
                                      evidence_ref="schedule-"+kind, sha256=sha256(content).hexdigest()))
    return manifest


class AcquisitionCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.group = "org-3"
        self.folder = self.root/"cases"/self.group
        self.opportunity = self.folder/"opportunity.json"
        self.queue = self.root/"queue.json"
        self.delivery = self.root/"delivery"
        self.filled = set()
        for stub in (patch.object(gates,"ROOT",self.root/"cases"),
                     patch("socket.socket.connect",side_effect=AssertionError("Offline only")),
                     patch("studio.connectors._http",side_effect=AssertionError("No services")),
                     patch("studio.connectors.clay_push",side_effect=AssertionError("No exports")),
                     patch("studio.discovery.live",side_effect=AssertionError("No live search")),
                     patch("subprocess.run",side_effect=AssertionError("Never execute a package"))):
            stub.start()
            self.addCleanup(stub.stop)
        self.brief = dict(request_ref="brief-2", recipient="Fictional Lab", buyer_role="direct_licensee",
                          use="evaluation", access="recipient_only", duration_days=180)
        review.write(self.root/"leads.json",[reviewed_candidate()])
        review.write(self.root/"brief.json",self.brief)
        review.write(self.root/"fit.json",imported_scope(False))

    def cli(self,offset,*args,json_output=True):
        with clock.at(day(offset)), patch.object(sys,"argv",["run.py",*map(str,args)]), redirect_stdout(StringIO()) as out:
            run.main()
        return json.loads(out.getvalue()) if json_output else out.getvalue()

    def enter(self,section,**values):
        record = review.read(self.opportunity)
        for key, value in values.items():
            self.assertIn(key,record[section])
            self.assertIsNone(record[section][key],key)
            self.assertNotIn((section,key),self.filled)
            self.filled.add((section,key))
            record[section][key]=value
        review.write(self.opportunity,record)

    def begin(self,invited=False):
        if invited:
            row=dict(reviewed_candidate(),contact=None,source_contact=None,published_business_route=False,sources=[])
            review.write(self.root/"leads.json",[row])
        self.cli(0,"scout","--input",self.root/"leads.json","--out",self.queue,
                 "--state",self.root/"state","--profile",offers.STUDIO_SCOPE,json_output=False)
        result = self.cli(0,"case","new",self.group,"--from-queue",self.queue,"--row",1,
                          "--channel","port","--brief",self.root/"brief.json","--studio-register",self.root/"fit.json")
        self.assertEqual(result["stage"],"intake")
        route=dict(permission_ref="permission-3",mandate_ref="mandate-3",fee_conflict_ref="conflicts-3",partner_opt_in=True)
        if invited:
            route["invitation_ref"]="invitation-3"
        self.assertEqual(set(result["missing"]),{"opportunity.json route."+k for k in route})
        record=review.read(self.opportunity)
        self.assertEqual(record["route"]["title_ref"],"title-3")
        self.assertEqual(record["prospect"]["legal_entity"],reviewed_candidate()["legal_entity"])
        self.assertEqual(record["brief"],self.brief)
        self.assertFalse((self.folder/"preview.json").exists())
        self.enter("route",**route)
        self.assertEqual(self.cli(0,"case","sync",self.group)["stage"],"outreach")

    def approve(self,offset,stage,reviewer,minutes):
        request = self.cli(offset,"checkpoint",self.group,"--stage",stage)
        self.assertEqual((request["stage"],request["status"]),(stage,"pending"))
        packet = review.read(self.folder/"preview.json")
        self.assertFalse(packet["sending_enabled"] or packet["purchase_enabled"] or packet["clearance_granted"])
        self.assertEqual(packet["fingerprint"],request["fingerprint"])
        result = self.cli(offset,"checkpoint",self.group,"--stage",stage,"--decision","approve",
                          "--reviewer",reviewer,"--minutes",minutes,"--confirm",request["fingerprint"])
        self.assertEqual(result["status"],"approve")
        return packet

    def test_port_introduction_through_hashed_delivery_and_feedback(self):
        self.cycle(invited=False)

    def test_code_and_art_only_from_open_signature_to_final_review(self):
        profile="code-and-art-v1"
        self.cli(0,"scout","--input",self.root/"leads.json","--out",self.queue,
                 "--state",self.root/"state","--profile",profile,json_output=False)
        self.cli(0,"case","new",self.group,"--from-queue",self.queue,"--row",1,
                 "--channel","desk","--brief",self.root/"brief.json")
        self.enter("route",permission_ref="permission-3")
        request=self.approve(0,"outreach","reviewer-1",6)
        self.assertIn("source code and original visual assets",request["body"])
        self.assertNotIn("chat",request["body"])
        self.enter("terms",contacted_on=day(1),manual_contact_ref="manual-3",replied_on=day(4),
                   qualified_quote_on=day(9),quote_ref="quote-3",commercial_ref="commercial-3",
                   entity_ref="entity-3",amount_minor=240000,currency="USD",pricing_model="fixed",
                   exclusivity="non_exclusive")
        self.approve(10,"terms","reviewer-2",18)
        schedule=imported_schedule(self.brief,self.delivery,profile=profile)
        self.assertEqual({f["kind"] for f in schedule["files"]},{"art","code"})
        review.write(self.root/"schedule.json",schedule)
        self.cli(46,"case","attach",self.group,"--schedule",self.root/"schedule.json")
        self.enter("outcome",observed_on=day(46),signed_on=day(45),reason="open",
                   outcome_ref="observed-3",technical_ref="technical-3",legal_ref="legal-3")
        self.cli(46,"verify-package",self.group,"--path",self.delivery,"--reviewer","reviewer-3","--minutes",15)
        pending=self.cli(47,"funnel")
        self.assertEqual(pending["summary"]["counts"]["package_checked"],1)
        self.assertEqual(pending["summary"]["counts"]["open"],1)
        self.assertFalse(pending["feedback_events"])
        record=review.read(self.opportunity)
        record["outcome"].update(accepted_on=day(70),observed_on=day(70),reason="accepted",outcome_ref="decision-3")
        review.write(self.opportunity,record)
        self.approve(70,"final","reviewer-4",13)
        report=self.cli(70,"funnel")
        self.assertEqual(report["by"]["offer"][profile]["counts"]["accepted"],1)
        self.assertEqual(report["windows"]["60"]["counts"]["package_checked"],1)
        self.assertEqual(report["windows"]["60"]["counts"]["accepted"],0)

    def test_invited_port_studio_without_public_inbox_can_attach_later_scope(self):
        self.cycle(invited=True)

    def cycle(self,invited):
        self.begin(invited=invited)
        packet=self.approve(0,"outreach","reviewer-1",7)
        self.assertEqual((packet["evidence_tier"],packet["channel"]),("C","port"))
        self.assertIn("180 days",packet["body"])
        self.assertEqual(self.cli(0,"case","status",self.group)["state"],"awaiting_terms")
        review.write(self.root/"confirmed.json",imported_scope(True))
        self.cli(6,"case","attach",self.group,"--studio-register",self.root/"confirmed.json")
        self.enter("terms",contacted_on=day(0),manual_contact_ref="human-contact-3",replied_on=day(4),
                   qualified_quote_on=day(9),quote_ref="quote-3",
                   entity_ref="entity-3",amount_minor=200000,currency="USD",pricing_model="fixed",
                   exclusivity="non_exclusive")
        packet=self.approve(10,"terms","reviewer-2",22)
        self.assertEqual(packet["terms"]["uses"],["evaluation"])
        self.assertEqual(packet["terms"]["commercial_ref"],"review-4")
        self.assertEqual(packet["terms"]["term_days"],180)
        manifest=imported_schedule(self.brief,self.delivery)
        review.write(self.root/"schedule.json",manifest)
        self.cli(46,"case","attach",self.group,"--schedule",self.root/"schedule.json")
        self.cli(46,"case","sync",self.group)
        self.assertEqual(self.cli(60,"funnel")["summary"]["counts"]["open"],1)
        self.enter("outcome",observed_on=day(123),signed_on=day(45),accepted_on=day(123),reason="accepted",
                   outcome_ref="outcome-3",legal_ref="legal-3",technical_ref="technical-3")
        with self.assertRaisesRegex(ValueError,"technical.json"):
            self.cli(123,"checkpoint",self.group,"--stage","final")
        self.assertEqual(self.cli(123,"case","status",self.group)["stage"],"verification")
        receipt=self.cli(123,"verify-package",self.group,"--path",self.delivery,
                         "--reviewer","reviewer-3","--minutes",17)
        self.assertEqual(receipt["evidence_level"],"hashed")
        self.assertEqual(receipt["manifest_sha256"],gates.digest(manifest))
        pending = self.cli(123,"funnel")
        self.assertEqual(pending["summary"]["counts"]["accepted"],0)
        self.assertEqual(pending["summary"]["counts"]["package_checked"],1)
        self.assertEqual(pending["by"]["origin"]["direct"]["counts"]["scope_confirmed"],1)
        self.assertEqual(pending["windows"]["60"]["counts"]["package_checked"],0)
        self.assertFalse(pending["feedback_events"])
        packet=self.approve(123,"final","reviewer-4",14)
        self.assertEqual(packet["technical"]["agreement_id"],manifest["agreement_id"])
        self.assertEqual(packet["outcome"]["revision"],"release-2")
        self.assertEqual([r["stage"] for r in review.read(self.folder/"reviews.json")],list(gates.STEPS))
        self.assertEqual(self.cli(124,"case","status","--all")["cases"][0]["state"],"reviewed")
        flow=self.cli(124,"funnel")
        self.assertEqual(flow["windows"]["60"]["counts"]["open"],1)
        self.assertEqual(flow["windows"]["60"]["counts"]["accepted"],0)
        self.assertEqual(flow["windows"]["180"]["counts"]["accepted"],1)
        self.assertEqual(flow["windows"]["365"]["counts"]["accepted"],1)
        self.assertEqual(flow["by"]["channel"]["port"]["counts"]["accepted"],1)
        self.assertEqual(flow["by"]["tier"]["C"]["counts"]["accepted"],1)
        self.assertEqual(flow["summary"]["median_days_from_contact"]["quote"],9)
        self.assertEqual(flow["summary"]["quote_bands"][0]["median_minor"],200000)
        self.assertEqual(flow["summary"]["logged_hours_per_accepted"],1)
        event,=flow["feedback_events"]
        self.assertEqual((event["agent"],event["group"],event["y"]),("lead",self.group,1))
        self.assertFalse(flow["learning_preview"]["automatic_activation"])
        self.assertEqual(flow["learning_preview"]["results"]["lead"]["decision"],"wait")
        lessons=self.cli(124,"lessons")
        self.assertEqual(lessons["completed"],[self.group])
        self.assertEqual(lessons["comparisons"],[])
        self.assertEqual(lessons["feedback_events"],flow["feedback_events"])
        self.assertFalse((self.root/"state").exists())

        # Marginal data entry, assuming external reviewed lead, brief, studio
        # register and seller schedule already exist. Count the changed fields,
        # group, row and route selection, all 4 IDs and minutes, 3 decisions and
        # 3 packet confirmations. Commands and paths are not data fields.
        self.assertEqual(len(self.filled),21+int(invited))
        self.assertLessEqual(len(self.filled)+3+4*2+3*2,40)

        self.cli(125,"case","opt-out",self.group)
        withdrawn=self.cli(125,"funnel")
        self.assertEqual(withdrawn["summary"]["counts"]["accepted"],0)
        self.assertEqual(withdrawn["summary"]["counts"]["opted_out"],1)
        self.assertFalse(withdrawn["feedback_events"])
        self.assertFalse(self.cli(125,"lessons")["feedback_events"])

    def test_port_permission_hold_and_studio_veto_survive_a_second_channel(self):
        self.begin()
        record=review.read(self.opportunity)
        record["route"]["partner_opt_in"]=False
        review.write(self.opportunity,record)
        with self.assertRaisesRegex(ValueError,"partner_opt_in"):
            self.cli(0,"checkpoint",self.group,"--stage","outreach")
        self.assertNotIn("body",review.read(self.folder/"preview.json"))
        self.cli(0,"case","opt-out",self.group)
        altered=dict(reviewed_candidate(),studio="Alternate Alias",legal_entity="Alternate Ltd",recipient_ref="route-4")
        review.write(self.root/"renamed.json",[altered])
        with self.assertRaisesRegex(ValueError,"suppressed"):
            self.cli(1,"case","new","org-4","--from-queue",self.root/"renamed.json","--row",1,"--channel","direct")
        self.assertFalse((gates.ROOT/"org-4").exists())

    def test_incomplete_quote_and_invalid_schedule_name_the_next_check_and_hide_old_packet(self):
        self.begin()
        self.approve(0,"outreach","reviewer-1",7)
        self.enter("terms",contacted_on=day(0),manual_contact_ref="manual-3",qualified_quote_on=day(6))
        missing=self.cli(6,"case","status",self.group)
        self.assertIn("opportunity.json terms.amount_minor",missing["missing"])
        self.assertIn("opportunity.json terms.replied_on",missing["missing"])
        data = review.read(self.opportunity)
        data["terms"]["qualified_quote_on"]=None
        data["schedule"]={"simulation":False,"studio":"Wrong"}
        review.write(self.opportunity,data)
        with self.assertRaisesRegex(ValueError,"schedule.studio"):
            self.cli(6,"checkpoint",self.group,"--stage","terms")
        self.assertNotIn("body",review.read(self.folder/"preview.json"))

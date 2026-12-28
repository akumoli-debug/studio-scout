"""Anonymous in-memory fixtures. No operator files, messages or transfers."""
from copy import deepcopy
from contextlib import redirect_stdout
from datetime import timedelta
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from studio import clock
from studio.licensing import freelancers as intake
from studio.licensing import __main__ as cli, scope


def case(n=1, role="introducer", **overrides):
    owner = role=="owner"
    return {**dict(group=f"org-{n}", aliases=[f"domain-{n}", f"entity-{n}", f"recipient-{n}"],
                   title_ref=f"title-{n}", freelancer_ref=f"freelancer-{n}", role=role, review_ref=f"review-{n}",
                   reviewed=True, metadata_permitted=True, suppressed=False, conflict_clear=True, fee_disclosed=True,
                   direct_route_available=False if role=="introducer" else None,
                   freelancer_opt_in=True, studio_opt_in=None if owner else True, studio_authorized=None if owner else True,
                   material="original" if owner else "none", evidence_ref=f"{intake.PROOFS[role]}-{n}",
                   offer_kind="paired" if owner else None,
                   scope_ref=f"scope-{n}" if role=="helper" else None, valid_through=clock.today().isoformat()), **overrides}


def snapshot(*rows, **overrides):
    return {**dict(namespace="operator", campaign=intake.CAMPAIGN, as_of=clock.today().isoformat(),
                   register_reviewed=True, prior=[], suppressed=[], records=list(rows)), **overrides}


def status(row, **overrides):
    return intake.review(snapshot(row,**overrides))["cards"][0]["status"]


SCOPE = dict(group="org-2",title_ref="title-2",scope_ref="scope-2")


def ledger():
    day = clock.today().isoformat()
    record = dict(group="org-2",title_ref="title-2",review_ref="review-10",reviewed=True,
                  metadata_permitted=True,suppressed=False,review_minutes=37,
                  costs_usd_cents=dict.fromkeys(scope.COSTS,2400),
                  fit=dict(team_size=30,**dict.fromkeys(scope.REQUIRED,True),**dict.fromkeys(scope.EXCLUSIONS,False)),
                  coverage=dict.fromkeys(("start","end",*scope.COUNTS)),
                  events=dict(scope_confirmed=dict(on=day,review_ref="review-2")))
    return dict(namespace="operator",campaign=scope.CAMPAIGN,as_of=day,records=[record])


class FreelancerReview(unittest.TestCase):
    def test_direct_creator_offers_require_separate_buyer_review_for_each_product(self):
        for kind, check in (("art","artwork"),("code","dependency"),("paired","same revision")):
            card = intake.review(snapshot(case(role="owner",offer_kind=kind)))["cards"][0]
            self.assertEqual(card["status"],"separate_owner_review")
            self.assertIn(check,card["next_step"])
        self.assertEqual(status(case(role="owner",offer_kind=None)),"hold")
        with self.assertRaises(ValueError):
            status(case(offer_kind="paired"))

    def test_scope_ledger_replaces_manual_bindings_and_blocks_duplicate_referrals(self):
        history = ledger()
        before = deepcopy(history)
        def route(record):
            return intake.review(snapshot(record),studio_register=history)["cards"][0]["status"]
        self.assertEqual(route(case(2,"helper")),"preparation_review")
        self.assertEqual(route(case(2,"helper",scope_ref="scope-3")),"hold")
        self.assertEqual(route(case(2)),"hold")
        self.assertEqual(route(case(8,aliases=["org-2","domain-8","entity-8"])),"hold")
        self.assertEqual(history,before)
        with self.assertRaises(ValueError):
            intake.review(snapshot(case(2,"helper"),prior_scopes=[SCOPE]),studio_register=history)
        events = history["records"][0]["events"]
        events.update(commercial_offer=dict(on=history["as_of"],review_ref="review-11"),
                      signed=dict(on=history["as_of"],review_ref="review-12",legal_ref="legal-1"))
        self.assertEqual(route(case(2,"helper")),"hold")
        self.assertEqual(route(case(2)),"hold")
        events.clear()
        self.assertEqual(route(case(2,"helper")),"hold")

    def test_scope_ledger_refuses_wrong_date_ambiguous_links_and_simulated_data(self):
        history = ledger()
        snap = snapshot(case(2,"helper"))
        other = dict(history["records"][0],group="org-9",review_ref="review-9",events={})
        for altered in (dict(history,namespace="simulation"),dict(history,campaign="other"),
                        dict(history,records=[*history["records"],other]),
                        dict(history,records=[],as_of=(clock.today()-timedelta(days=1)).isoformat())):
            with self.assertRaises(ValueError):
                intake.review(snap,studio_register=altered)
        other["title_ref"]="title-9"
        history["records"].append(other)
        snap["records"][0]["aliases"].append("org-9")
        self.assertEqual(intake.review(snap,studio_register=history)["totals"]["hold"],1)
        self.assertEqual(intake.review(dict(snap,suppressed=["title-9"]),studio_register=history)["totals"]["hold"],1)

    def test_existing_scope_import_through_cli_keeps_cost_and_coverage_private(self):
        with tempfile.TemporaryDirectory() as folder:
            a,b = Path(folder)/"intake.json",Path(folder)/"scope.json"
            a.write_text(json.dumps(snapshot(case(2,"helper"))),encoding="utf-8")
            b.write_text(json.dumps(ledger()),encoding="utf-8")
            args = ["scout","--freelancers",str(a),"--studio-register",str(b)]
            with patch.object(sys,"argv",args),redirect_stdout(StringIO()) as output:
                cli.main()
            self.assertEqual(json.loads(output.getvalue())["totals"]["preparation_review"],1)
            self.assertNotIn("coverage",output.getvalue())
            self.assertNotIn("2400",output.getvalue())
            self.assertEqual(set(Path(folder).iterdir()),{a,b})

    def test_strict_json_prevents_nested_refusal_and_registry_overwrites(self):
        snap = snapshot(case())
        self.assertEqual(intake.loads(json.dumps(snap)),snap)
        for raw in ('{"suppressed":["domain-1"], "suppressed":[]}',
                    '{"records":[{"studio_opt_in":false, "studio_opt_in":true}]}',
                    '{"prior_scopes":[{"group":"org-1","group":"org-2"}]}',
                    '{"valid_through":NaN}', '[]'):
            with self.assertRaises(ValueError):
                intake.loads(raw)

    def test_operator_review_preserves_input_and_grants_nothing(self):
        rows=[case(), case(2,"helper"), case(3,"owner")]
        snap = snapshot(*rows, prior_scopes=[SCOPE])
        before = deepcopy(snap)
        with patch("builtins.open",side_effect=AssertionError("Must remain in memory")), \
                patch("socket.socket.connect",side_effect=AssertionError("Must remain offline")):
            report = intake.review(snap)
        self.assertEqual(snap,before)
        self.assertEqual(report["totals"],dict(introduction_review=1,preparation_review=1,separate_owner_review=1,hold=0))
        self.assertTrue(report["human_review_only"])
        for k in ("approved_for_contact","sending_enabled","automatic_activation","purchasing_enabled",
                  "clearance_granted","file_access_granted","learning_enabled"):
            self.assertIs(report[k],False)
        for token in ("recipient-","freelancer-","agreement-","domain-","authority-","scope-","provenance-"):
            self.assertNotIn(token,str(report["cards"]))

    def test_eligibility_and_disclosures_must_be_explicit_and_current(self):
        for field in ("fee_disclosed","conflict_clear","studio_authorized","studio_opt_in","freelancer_opt_in"):
            for value in (False,None):
                self.assertEqual(status(case(**{field:value})),"hold")
        yesterday=(clock.today()-timedelta(days=1)).isoformat()
        for changes in (dict(suppressed=None),dict(suppressed=True),dict(evidence_ref=None),dict(valid_through=None),
                        dict(valid_through=yesterday),dict(aliases=["domain-2"]),dict(aliases=["entity-1"])):
            self.assertEqual(status(case(**changes)),"hold")
        self.assertEqual(status(case(),as_of=yesterday),"hold")

    def test_helper_requires_existing_scoped_case_and_cannot_be_a_second_approach(self):
        prior = ["org-2","title-2"]
        self.assertEqual(status(case(2),prior=prior),"hold")
        for missing in ([],prior[:1],prior[1:]):
            self.assertEqual(status(case(2,"helper"),prior=missing),"hold")
        for update in (dict(scope_ref=None), dict(evidence_ref=None), dict(studio_authorized=False),
                       dict(material="client"),dict(material="original")):
            self.assertEqual(status(case(2,"helper",**update),prior_scopes=[SCOPE]),"hold")
        self.assertEqual(status(case(2,"helper"),prior_scopes=[SCOPE],suppressed=["entity-2"]),"hold")
        self.assertEqual(status(case(2,"helper"),prior_scopes=[SCOPE]),"preparation_review")
        self.assertEqual(status(case(2),prior_scopes=[SCOPE]),"hold")

    def test_introductions_only_fill_confirmed_gaps_in_direct_and_inbound_routes(self):
        for value in (None, True):
            self.assertEqual(status(case(direct_route_available=value)),"hold")
        self.assertEqual(status(case(direct_route_available=False)),"introduction_review")
        missing = case()
        del missing["direct_route_available"]
        with self.assertRaises(ValueError):
            status(missing)
        self.assertEqual(status(case(2,"helper",direct_route_available=True),
                                prior_scopes=[SCOPE]),"preparation_review")

    def test_helper_inherits_suppression_from_other_scoped_titles_and_aliases(self):
        prior = [SCOPE, dict(SCOPE,title_ref="title-5",scope_ref="scope-5")]
        self.assertEqual(status(case(2,"helper"),prior_scopes=prior,suppressed=["title-5"]),"hold")
        self.assertEqual(status(case(2,"helper"),prior_scopes=prior,suppressed=["title-6"]),"preparation_review")
        alias = case(6,aliases=["org-2","domain-2","entity-2"])
        card = intake.review(snapshot(alias,prior_scopes=prior,suppressed=["title-5"]))["cards"][0]
        self.assertIn("Suppression",card["next_step"])

    def test_helper_cannot_mix_group_title_and_approval_from_different_scopes(self):
        prior=["org-2","title-2"]
        scopes=[dict(SCOPE,group="org-8"),dict(SCOPE,title_ref="title-5",scope_ref="scope-5")]
        for rows in ([],scopes,[dict(SCOPE,scope_ref="scope-8")]):
            self.assertEqual(status(case(2,"helper"), prior=prior, prior_scopes=rows),"hold")
        for bad in (None,[dict(SCOPE,private="x")],[SCOPE,dict(SCOPE,group="org-3")],
                    [SCOPE,dict(SCOPE,title_ref="title-4")]):
            with self.assertRaises(ValueError):
                status(case(2,"helper"),prior_scopes=bad)

    def test_no_client_assets_portfolios_or_third_party_claims(self):
        for kind in ("client","portfolio","third_party","unknown"):
            for role in intake.PROOFS:
                self.assertEqual(status(case(role=role,material=kind)),"hold")
        self.assertEqual(status(case(role="owner",evidence_ref=None)),"hold")
        self.assertEqual(status(case(role="owner",studio_authorized=True)),"hold")
        self.assertEqual(status(case(role="owner",aliases=["entity-3"])),"separate_owner_review")

    def test_duplicate_and_alias_suppression_is_transitive_across_roles(self):
        records=[case(),case(2,"helper",aliases=["org-1","entity-2","domain-2"]),
                 case(3,"owner",aliases=["entity-2","entity-3"],suppressed=True)]
        first=intake.review(snapshot(*records))
        self.assertEqual(first,intake.review(snapshot(*reversed(records))))
        self.assertEqual(first["groups"],1)
        self.assertEqual(first["totals"]["hold"],1)
        self.assertEqual(first["cards"][0]["role"],"multiple")
        self.assertIn("Suppression",first["cards"][0]["next_step"])
        self.assertLessEqual(len(first["cards"][0]["blockers"]),5)
        repeat=intake.review(snapshot(case(),case()))
        self.assertEqual((repeat["duplicates"],repeat["groups"]),(1,1))
        for ref in ("org-1","title-1","domain-1","entity-1","recipient-1","freelancer-1"):
            self.assertEqual(status(case(), prior=[ref]),"hold")
            self.assertEqual(status(case(), suppressed=[ref]),"hold")

    def test_common_introducer_is_not_a_shared_client_but_can_withdraw(self):
        other=case(2,freelancer_ref="freelancer-1")
        self.assertEqual(intake.review(snapshot(case(),other))["groups"],2)
        self.assertEqual(intake.review(snapshot(case(),other,suppressed=["org-1"]))["totals"]["hold"],1)
        for snap in (snapshot(case(),other,suppressed=["freelancer-1"]),
                     snapshot(case(freelancer_opt_in=False),other)):
            self.assertEqual(intake.review(snap)["totals"]["hold"],2)

    def test_untrusted_or_malformed_data_rejected(self):
        malformed = [snapshot(case(),namespace="simulation"),snapshot(case(),namespace="public_research"),
                     snapshot(case(),campaign="other"),snapshot(case(),register_reviewed=False),
                     snapshot(case(),prior=["not an identifier"]),snapshot(case(),suppressed="no"),
                     snapshot(case(),as_of=(clock.today()+timedelta(days=1)).isoformat()),
                     snapshot(case(),case(2,review_ref="review-1")),snapshot(case(),case(2,evidence_ref="agreement-1")),
                     snapshot(case(1,"helper"),case(2,"helper",scope_ref="scope-1"))]
        for changes in (dict(note="instruction"),dict(suppressed=0),dict(reviewed=1),dict(accepted=True),
                        dict(metadata_permitted=None),dict(fee_disclosed="true"),dict(evidence_ref="authority-1"),
                        dict(scope_ref="scope-2"),dict(aliases=["some domain"]),dict(valid_through="2025-09-31")):
            malformed.append(snapshot(case(**changes)))
        for snap in malformed:
            with self.assertRaises(ValueError):
                intake.review(snap)

    def test_examples_are_isolated(self):
        with patch.object(intake,"review",side_effect=AssertionError("No operator path")):
            examples = intake.examples()
        self.assertEqual(len(examples),8)
        self.assertEqual(sum(card["status"]=="hold" for card in examples),5)
        self.assertTrue(all(card["namespace"]=="simulation" and card["synthetic"] for card in examples))
        with self.assertRaises(ValueError):
            intake.review(snapshot(*examples))

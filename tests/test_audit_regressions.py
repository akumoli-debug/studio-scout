"""Offline audit reproductions. Every file, date and identity is a temporary fixture."""
from datetime import timedelta
import json
import os
import unittest

from studio import checkpoints as gate, clock, deals, eligibility, package_check, pipeline, publishers, review, suppression

if __package__:
    from . import test_rl
else:
    import test_rl


class AuditGates(unittest.TestCase):
    def setUp(self):
        self.c = test_rl.Checkpoints()
        self.addCleanup(self.c.doCleanups)
        self.c.setUp()

    def approve(self,stage,person,minutes=5):
        c = self.c
        token = c.check(stage=stage)["fingerprint"]
        return c.check(stage=stage,decision="approve",reviewer=f"reviewer-{person}",confirm=token,minutes=minutes)

    def through_terms(self):
        self.approve("outreach",1)
        self.approve("terms",2)

    def test_typed_receipt_or_fabricated_hash_cannot_earn_acceptance(self):
        c = self.c
        self.through_terms()
        for i,f in enumerate(c.manifest["files"]):
            f["sha256"] = str(i)*64
        c.write("manifest",c.manifest)
        c.receipt()
        with self.assertRaisesRegex(ValueError,"package check"):
            c.check(stage="final")
        with self.assertRaisesRegex(ValueError,"sha256"):
            gate.verify_package(c.group,c.package,"reviewer-4")
        state = gate.observation(c.group)
        self.assertEqual(state["approved"],["outreach","terms"])
        self.assertEqual(state["evidence_level"],"asserted")
        self.assertFalse(state["credited"])
        self.assertFalse(gate.lessons()["proposals"])
        self.assertNotIn("body",review.read(c.folder/"preview.json"))
        accepted = dict(group=c.group,match="pair-1",wave=1,offer=publishers.OFFER,reviewed=True,
                        arm="catalog",reason="accepted",age_days=180,reply_day=1,qualified_quote_day=7,
                        signed_day=33,accepted_day=123)
        advisory = publishers.advisory([accepted])
        self.assertEqual(advisory["research"],"balanced")
        self.assertEqual(advisory["by_arm"]["catalog"]["asserted_acceptances"],1)
        self.assertEqual(advisory["by_arm"]["catalog"]["accepted"],0)
        self.assertIn("Unverified acceptance claims",publishers.summary(advisory))

    def test_technical_reviewer_terms_and_final_must_be_distinct(self):
        c = self.c
        self.approve("outreach",1)
        with self.assertRaisesRegex(ValueError,"reviewer"):
            self.approve("terms",1)
        self.approve("terms",2)
        with self.assertRaisesRegex(ValueError,"reviewer"):
            gate.verify_package(c.group,c.package,"reviewer-2")
        result=gate.verify_package(c.group,c.package,"reviewer-4")
        self.assertFalse(result["clearance_granted"])
        self.assertEqual(result["evidence_level"],"hashed")
        for person in (2,4):
            with self.assertRaisesRegex(ValueError,"reviewer"):
                self.approve("final",person)
        self.approve("final",3)
        state=gate.observation(c.group)
        self.assertEqual([e["minutes"] for e in state["history"]],[5,5,5])
        self.assertTrue(state["credited"])
        self.assertEqual(state["evidence_level"],"hashed")

    def test_changed_missing_and_unlisted_package_invalidate_learning(self):
        c = self.c
        c.approve_all()
        file = next(c.package.iterdir())
        original=file.read_bytes()
        file.write_bytes(original+b"extra")
        self.assertFalse(gate.lessons()["proposals"])
        self.assertFalse(gate.observation(c.group)["credited"])
        file.unlink()
        with self.assertRaisesRegex(ValueError,"missing"):
            c.check()
        file.write_bytes(original)
        extra=c.package/"run.py"
        extra.write_bytes(b"raise RuntimeError()")
        with self.assertRaisesRegex(ValueError,"omits"):
            c.check()
        extra.unlink()
        self.assertTrue(gate.observation(c.group)["credited"])

    def test_package_walk_rejects_links_traversal_case_aliases_and_empty_files(self):
        c = self.c
        files=c.manifest["files"]
        original=c.package/files[0]["id"]
        stored=c.root/"stored"
        original.rename(stored)
        original.symlink_to(stored)
        with self.assertRaises(ValueError):
            package_check.verify(c.package,files)
        original.unlink()
        os.link(stored,original)
        with self.assertRaises(ValueError):
            package_check.verify(c.package,files)
        original.unlink()
        original.touch()
        with self.assertRaises(ValueError):
            package_check.verify(c.package,files)
        original.unlink()
        nested=c.package/"parts"
        nested.mkdir()
        name="parts/item"
        stored.rename(c.package/name)
        files[0]["path"]=name
        self.assertEqual(package_check.verify(c.package,files),str(c.package.resolve()))
        for path in ("../parts/item","/parts/item","parts/./item","parts\\item","parts//item","parts/../parts/item"):
            with self.assertRaises(ValueError):
                package_check.verify(c.package,[dict(files[0],path=path),*files[1:]])
        with self.assertRaises(ValueError):
            package_check.verify(c.package,[*files,dict(files[0],path=name.upper())])

    def test_build_assertion_needs_hash_before_negative_package_credit(self):
        c=self.c
        c.write("outcome",dict(c.final,accepted_day=None,reason="build"))
        self.through_terms()
        self.approve("final",3)
        self.assertEqual(gate.observation(c.group)["approved"],list(gate.STEPS))
        self.assertFalse(gate.observation(c.group)["credited"])
        self.assertFalse(gate.lessons()["proposals"])
        gate.verify_package(c.group,c.package,"reviewer-4")
        self.approve("final",3)
        self.assertEqual(gate.lessons()["proposals"][0]["samples"]["specific"],dict(observed=1,accepted=0))

    def test_opt_out_follows_company_entity_domain_recipient_and_alias(self):
        c=self.c
        c.write("prospect",dict(c.row,opt_out=True,studio_aliases=["Sunset Cast LLC"]))
        # Replacing the local case or even deleting the veto cannot undo its registration.
        c.write("prospect",c.row)
        for row in (dict(studio=c.row["studio"]+" Inc."),dict(studio="Sunset Cast"),
                    dict(legal_entity=c.row["legal_entity"].upper()),dict(domain=c.row["domain"].upper()),
                    dict(recipient_ref=c.row["recipient_ref"].upper())):
            self.assertTrue(eligibility.suppressed(row))
            self.assertEqual(deals.route(row)["status"],"hold")
        register=(gate.ROOT.parent/"suppression.jsonl").read_text()
        self.assertNotIn(c.row["domain"],register)
        self.assertNotIn(c.row["studio"],register)
        self.assertEqual(len(register.splitlines()),1)
        self.assertFalse(eligibility.suppressed(dict(studio="Another company")))
        two=gate.ROOT/"org-2"
        two.mkdir()
        for name,item in (("case",dict(c.case,group="org-2",recipient_ref="route-2")),
                          ("prospect",dict(c.row,recipient_ref="route-2")),("coach",c.report)):
            review.write(two/(name+".json"),item)
        with self.assertRaisesRegex(ValueError,"Opt-out"):
            gate.checkpoint("org-2")
        self.assertNotIn("body",review.read(two/"preview.json"))
        self.assertEqual(pipeline.research(c.row,mode="business")["status"],"hold")

    def test_manual_outcome_edit_blocks_other_case_even_before_outreach(self):
        c=self.c
        (c.folder/"outcome.json").write_text(json.dumps(dict(c.final,reason="opt_out")))
        suppression.reconcile()
        self.assertTrue(suppression.suppressed(c.row))
        with self.assertRaisesRegex(ValueError,"Opt-out"):
            c.check()

    def test_edited_single_record_veto_before_projection_and_register_tamper(self):
        c=self.c
        c.write("prospect",dict(c.row,evidence_tier="C",invited_case=True,
                                route_proof=dict(invitation_ref="review-2")))
        with self.assertRaisesRegex(ValueError,"opportunity.json"):
            c.check()
        self.assertNotIn("body",review.read(c.folder/"preview.json"))
        c.write("prospect",c.row)
        two=gate.ROOT/"org-2"
        two.mkdir()
        review.write(two/"opportunity.json",dict(prospect=c.row,outcome=dict(reason="opt_out")))
        self.assertTrue(suppression.suppressed(c.row))
        (gate.ROOT.parent/"suppression.jsonl").write_text("invalid")
        with self.assertRaisesRegex(ValueError,"suppression.jsonl"):
            c.check()

    def test_optional_experiment_day_123_acceptance_and_consistent_cutoffs(self):
        c=self.c
        c.write("case",{k:v for k,v in c.case.items() if k not in gate.ASSIGNMENT})
        (c.folder/"coach.json").unlink()
        start=clock.today()
        def day(i):
            return (start+timedelta(days=i)).isoformat()
        self.approve("outreach",1)
        terms=dict(offer=publishers.OFFER,manual_contact_ref="human-1",quote_ref="quote-1",
                   commercial_ref="terms-1",entity_ref="entity-1",applied_action=None,
                   contacted_on=day(0),replied_on=day(5),qualified_quote_on=day(20),
                   amount_minor=120000,currency="USD",pricing_model="fixed",term_days=90,
                   uses=["evaluation"],exclusivity="non_exclusive")
        c.write("terms",terms)
        with clock.at(day(20)):
            self.approve("terms",2)
        final={k:v for k,v in c.final.items() if not k.endswith("_day") and k!="age_days"}
        c.write("outcome",dict(final,observed_on=day(123),signed_on=day(45),accepted_on=day(123)))
        with clock.at(day(123)):
            gate.verify_package(c.group,c.package,"reviewer-4")
            self.approve("final",3)
            observed=gate.observation(c.group)
            self.assertTrue(observed["credited"])
            self.assertEqual(observed["record"]["accepted_day"],123)
            self.assertEqual(publishers.snapshot(observed["record"],60)["reason"],"open")
            self.assertEqual(publishers.snapshot(observed["record"],180)["reason"],"accepted")
            self.assertEqual(gate.lessons()["completed"],[c.group])
            self.assertEqual(gate.lessons()["comparisons"],[])
            self.assertEqual(gate.lessons()["proposals"],[])
            with self.assertRaisesRegex(ValueError,"Renew"):
                c.check(stage="outreach")
            c.write("prospect",dict(c.row,do_not_contact=True))
            self.assertFalse(gate.observation(c.group)["credited"])
            with self.assertRaisesRegex(ValueError,"Opt-out"):
                c.check(stage="final")

    def test_previous_offsets_allow_late_acceptance_and_incomplete_folders_are_isolated(self):
        c=self.c
        c.write("outcome",dict(c.final,age_days=180,signed_day=45,accepted_day=123))
        c.approve_all()
        (gate.ROOT/"org-2").mkdir()
        results=gate.lessons()
        self.assertEqual(results["completed"],[c.group])
        self.assertEqual(results["held"],["org-2"])
        self.assertEqual(results["problems"][0]["group"],"org-2")
        self.assertIn("case.json",results["problems"][0]["problem"])
        self.assertEqual(results["comparisons"][0]["by_arm"]["guided"]["accepted"],1)
        self.assertEqual(gate.observation(c.group)["record"]["accepted_day"],123)

    def test_dates_amount_scope_and_eligibility_before_review(self):
        c=self.c
        self.approve("outreach",1)
        day=clock.today().isoformat()
        terms=dict(offer=publishers.OFFER,manual_contact_ref="human-1",quote_ref="quote-1",
                   commercial_ref="terms-1",entity_ref="entity-1",applied_action="specific",
                   contacted_on=day,replied_on=day,qualified_quote_on=day,
                   amount_minor=100,currency="USD",pricing_model="fixed",term_days=90,
                   uses=["evaluation"],exclusivity="non_exclusive")
        for change in (dict(amount_minor=True),dict(amount_minor=-1),dict(currency="usd"),dict(pricing_model=""),
                       dict(exclusivity=None),dict(uses=["training"]),dict(term_days=180),
                       dict(replied_on=None),dict(contacted_on=(clock.today()-timedelta(days=1)).isoformat()),
                       dict(qualified_quote_on=(clock.today()+timedelta(days=1)).isoformat())):
            c.write("terms",dict(terms,**change))
            with self.assertRaisesRegex(ValueError,"terms.json"):
                c.check()
        c.write("terms",terms)
        self.approve("terms",2)
        with self.assertRaisesRegex(ValueError,"outcome.json"):
            c.check(stage="final")

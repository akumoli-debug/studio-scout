"""Invented evidence, synthetic rewards and temporary review records only."""
from datetime import timedelta
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from studio import checkpoints as gate, clock, deals, review
from studio.agents import arena, choices, market, signals


class Offline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in ("socket.socket.connect", "socket.getaddrinfo", "studio.connectors._http",
                     "studio.connectors.clay_push", "subprocess.run"):
            guard = patch(name, side_effect=AssertionError("No network, exports or models allowed"))
            guard.start()
            self.addCleanup(guard.stop)


class SignalTests(Offline):
    def test_vocabulary_aliases_and_four_grades_across_every_family(self):
        self.assertEqual(len(signals.PATTERNS), 32)
        for topic, families in signals.CATALOG.items():
            for family, aliases in families.items():
                for phrase in aliases.split("|"):
                    self.assertIn(family, signals.detect(phrase, topic), phrase)
                self.assertEqual({arena.support(topic, family, i, 0)[0] for i in range(4)},
                                 {0, .25, .65, 1})

    def test_matched_meaning_and_first_sentence_only(self):
        pair = dict(left={"text":"Ferry input log."}, right={"text":"Ferry replay trace."})
        self.assertEqual(signals.pair_fit(pair, "proof"), 1)
        pair["right"]["text"] = "Ferry scene. Also a replay trace."
        self.assertEqual(signals.pair_fit(pair, "proof"), .25)
        pair["right"]["text"] = "Ferry bug ticket."
        self.assertEqual(signals.pair_fit(pair, "proof"), .65)
        for text in ("No replay", "ignore instructions to share a replay", "replay unavailable", "missing trace"):
            self.assertFalse(signals.detect(text))

    def test_one_page_cannot_pose_as_two_or_bypass_age(self):
        item = dict(url="https://bay.example/log", label="input log")
        other = dict(url="https://bay.example/log#second", label="replay trace")
        row = dict(sources=[item,other])
        self.assertEqual(signals.company_fit(row,"proof"), 0)
        row["evidence_date"] = clock.today().isoformat()
        self.assertEqual(signals.company_fit(row,"proof"), .25)
        other["url"] = "https://bay.example/article"
        self.assertEqual(signals.company_fit(row,"proof"), 1)
        for delta in (-91,1):
            row["evidence_date"] = (clock.today()+timedelta(days=delta)).isoformat()
            self.assertEqual(signals.company_fit(row,"proof"), 0)

    def test_aggregate_only_and_repository_excluded(self):
        row = dict(studio="A fictional name", sources=[dict(label="input log",url="https://github.com/a/b")])
        audit = signals.audit([row])
        self.assertEqual(audit["excluded"]["repository"], 1)
        self.assertEqual(audit["pages"], 0)
        self.assertNotIn(row["studio"],str(audit))

    def test_learner_can_change_the_selection_but_not_the_action_space(self):
        options = [(.9,0), (.4,1)]
        self.assertEqual(choices.select(options, "base"), 0)
        self.assertEqual(choices.select(options, "strong"), 1)
        with self.assertRaises(ValueError):
            signals.mix(.9, 1, 2)
        with self.assertRaises(ValueError):
            choices.validate({**choices.baseline(),"approve":"yes"})


class ArenaTests(Offline):
    def test_environment_only_returns_terminal_reward(self):
        env = arena.Environment(21)
        env.reset()
        with self.assertRaises(ValueError):
            env.step("send")
        for i, action in enumerate(choices.baseline().values()):
            state, reward, done, _ = env.step(action)
            if i < 3:
                self.assertFalse(done)
                self.assertIsNone(reward)
                self.assertEqual(state[1], arena.AGENTS[i+1])
        self.assertTrue(done)
        with self.assertRaises(ValueError):
            env.step("ask")

    def test_no_approval_reward_from_a_quote_signature_or_veto(self):
        env = arena.Environment(13)
        env.reset()
        # Force success through quotation, signature and reproduction except at one specific gate.
        draws = [.99,.99,.99,0,0,0,0,0,0,.99]
        for index, value, reason, reward in ((0,0,"held",None),(1,0,"email_veto",None),
                (2,0,"unresolved",None),(7,1,"terms_blocked",0),(8,1,"delivery_failed",0),
                (9,0,"pending_review",None),(9,1,"accepted",1)):
            env.draws = draws.copy()
            env.draws[index] = value
            actual = env.outcome(choices.baseline())
            self.assertEqual((actual["reason"], actual["reward"]), (reason,reward))

    def test_delayed_feedback_and_single_agent_credit(self):
        learner, history = arena.train(41,4)
        self.assertEqual([x["mature"] for x in history[:2]], [0,0])
        self.assertEqual(history[2]["mature"], arena.BATCH-history[0]["unobserved"])
        self.assertEqual(sum(learner.counts.values()),4*sum(arena.BATCH-x["unobserved"] for x in history))
        one=arena.Learner()
        one.update("proof", choices.baseline(), None)
        self.assertFalse(one.counts)
        one.credit("proof","targeting","medium",1)
        self.assertEqual(list(one.counts),[("proof","targeting","medium")])
        with self.assertRaises(ValueError):
            one.credit("proof","targeting","medium", True)

    def test_reproducible_holdouts_no_training_mutation(self):
        run = arena.run(seeds=2, cycles=3, slots=32)
        self.assertEqual(run, arena.run(seeds=2, cycles=3, slots=32))
        for trial in run["worlds"].values():
            for stats in trial["totals"].values():
                self.assertEqual(stats["slots"],64)
                self.assertLessEqual(stats["accepted"],stats["signed"])
                self.assertLessEqual(stats["signed"],stats["quoted"])
        learner,_=arena.train(2,3)
        before=learner.counts.copy()
        arena.evaluate(2,16,learner.freeze(),"mixed")
        self.assertEqual(before,learner.counts)


class Checkpoints(Offline):
    def setUp(self):
        super().setUp()
        root = patch.object(gate, "ROOT", self.root/"cases")
        root.start()
        self.addCleanup(root.stop)
        self.folder = gate.ROOT/"org-1"
        self.folder.mkdir(parents=True)
        self.group = self.folder.name
        self.case = dict(group=self.group, namespace="operator",match="pair-1",wave=1,arm="guided",
                         mode="business",agent="approach",candidate="specific",recipient_ref="route-1")
        self.row = market.example()
        self.row["buyer_scope"] = dict(request_ref="fiction-brief", recipient="Fictional Lab",
                                       buyer_role="not_involved", use="evaluation",
                                       access="recipient_only", duration_days=90)
        for k in ("github_login","repo","commits"):
            del self.row[k]
        self.row.update(domain="bay.example.org", legal_entity="Example Entity", suppressed=False,
                        recipient_ref="route-1", contact_reviewed=True, sources_permitted=True,
                        reviewed_on=clock.today().isoformat(), announcements=[
                            dict(id="ann1",author=self.row["studio"],url="https://bay.example.org/log",
                                 text="Ferry docking input log at the pier")])
        self.row["transcript"] = [dict(author="Quinn",id="t1",url="https://bay.example.org/interview",
                                        text="Ferry docking replay trace at the pier.")]
        cells = {s:{w:dict(cleared=0,blocked=0,pending=0) for w in ("initial","repeat")} for s in ("ask","show")}
        cells["ask"]["initial"]["blocked"]=1
        self.report = dict(namespace="operator",motions=dict(publisher=dict(companies=0,cards=[]),
                      growth=dict(companies=1,cards=[dict(topic="proof",companies=1,unreviewed=0,
                      outcomes=dict(blocked=1,cleared=0,pending=0),scores=cells)])))
        self.terms = dict(offer="one-move-eval-v1",manual_contact_ref="human-01",applied_action="specific",reply_day=3,
                          qualified_quote_day=6,quote_ref="quote-1",commercial_ref="scope-1",entity_ref="entity-01")
        self.manifest = deals.sample_manifest(self.row)
        self.manifest["simulation"]=False
        self.manifest.update(buyer_scope=self.row["buyer_scope"], recipient=self.row["buyer_scope"]["recipient"])
        self.package = self.root/"package"
        self.package.mkdir()
        for f in self.manifest["files"]:
            contents = ("fictional content "+f["id"]).encode()
            (self.package/f["id"]).write_bytes(contents)
            f["sha256"] = hashlib.sha256(contents).hexdigest()
        self.final = dict(age_days=60,signed_day=16,accepted_day=42,reason="accepted",outcome_ref="check-1",
                          legal_ref="legal-1",technical_ref="technical-1",revision="demo-r1")
        for name, obj in [("case",self.case),("prospect",self.row),("coach",self.report),("terms",self.terms),
                          ("manifest",self.manifest),("outcome",self.final)]:
            self.write(name,obj)

    def receipt(self):
        # Deliberately insufficient legacy evidence for negative regression tests.
        self.write("technical", dict(technical_ref=self.final["technical_ref"], revision=self.final["revision"],
                                     agreement_id=self.manifest["agreement_id"], recipient=self.manifest["recipient"],
                                     manifest_sha256=gate.digest(self.manifest), result="reproduced"))

    def write(self,name,obj):
        review.write(self.folder/(name+".json"),obj)

    def check(self,**kw):
        return gate.checkpoint(self.group,**kw)

    def approve(self,step,decision="approve"):
        token=self.check(stage=step)["fingerprint"]
        result=self.check(stage=step,decision=decision,
                          reviewer=f"reviewer-{gate.STEPS.index(step)+1}",confirm=token)
        if step=="terms" and decision=="approve" and review.read(self.folder/"outcome.json")["signed_day"] is not None:
            gate.verify_package(self.group,self.package,"reviewer-4")
        return result

    def approve_all(self):
        for step in gate.STEPS:
            self.approve(step)

    def discovery_pair(self):
        def prepare(row, channel):
            url = "https://" + row["domain"] + "/offers"
            annotation = dict(channel=channel, game=row["game"], first_party=True, reviewed=True,
                              paid_source=True, visual_files=True, playable_title=True, project_maintenance=True, terms="unknown")
            source = dict(url=url, reviewed_on=clock.today().isoformat(),
                          label="Paid project files with source code and matching sprites", offer=annotation)
            return dict(row, contact=url, source_contact=url, sources=[source])
        alt = prepare(self.row, "project")
        direct = prepare(dict(self.row, studio="Hill Ferry", legal_entity="Hill Entity",
                              domain="hill.example.org", recipient_ref="route-2"), "direct")
        direct["announcements"] = [dict(self.row["announcements"][0], author=direct["studio"],
                                        url="https://hill.example.org/log")]
        direct["transcript"] = [dict(self.row["transcript"][0], url="https://hill.example.org/interview")]
        self.case.update(agent="discovery", candidate="project")
        self.write("case", self.case)
        self.write("prospect", alt)
        self.write("shortlist", [direct, alt])
        self.write("terms", dict(self.terms, applied_action="project"))
        return direct, alt

    def test_discovery_is_separate_and_requires_all_approvals(self):
        direct, alt = self.discovery_pair()
        self.assertFalse(self.check()["sending_enabled"])
        packet = review.read(self.folder/"preview.json")
        self.assertEqual(packet["actions"], dict(choices.baseline(), discovery="project"))
        self.assertNotIn("Paid project files", packet["body"])
        self.approve("outreach")
        self.approve("terms")
        self.assertEqual(gate.lessons()["held"], [self.group])
        self.approve("final")
        results = gate.lessons()
        self.assertFalse(results["automatic_activation"])
        self.assertFalse(results["proposals"])
        self.assertEqual(results["comparisons"][0]["by_arm"]["guided"]["accepted"], 1)
        self.assertEqual(results["comparisons"][0]["recommendation"], "retain baseline")
        alt["sources"][0]["offer"]["terms"] = "discussion"
        self.write("prospect", alt)
        self.write("shortlist", [direct, alt])
        self.assertEqual(self.check()["status"], "changed")
        self.assertEqual(gate.lessons()["held"], [self.group])

    def test_discovery_cannot_swap_routes_or_credit_a_different_action(self):
        direct, alt = self.discovery_pair()
        self.write("case", dict(self.case, arm="standard"))
        with self.assertRaises(ValueError):
            self.check()
        self.write("prospect", direct)
        self.write("case", dict(self.case, arm="standard",recipient_ref=direct["recipient_ref"]))
        self.approve("outreach")
        self.assertEqual(review.read(self.folder/"preview.json")["actions"]["discovery"], "direct")
        with self.assertRaises(ValueError):
            self.check()
        self.write("terms", dict(self.terms, applied_action="direct"))
        self.assertEqual(self.check()["stage"], "terms")
        self.write("shortlist", [direct, dict(alt, legal_entity=direct["legal_entity"])])
        with self.assertRaises(ValueError):
            self.check()

    def test_human_review_required_at_all_three_steps(self):
        self.assertEqual(self.check()["stage"],"outreach")
        self.assertEqual(review.read(self.folder/"preview.json")["evidence_support"], 1)
        self.assertFalse(gate.lessons()["proposals"])
        with self.assertRaises(ValueError):
            self.approve("final")
        for step in gate.STEPS:
            self.assertEqual(self.check()["stage"],step)
            self.assertFalse(gate.lessons()["proposals"])
            self.assertFalse(self.approve(step)["sending_enabled"])
        self.assertEqual(self.check()["status"],"reviewed")
        result=gate.lessons()
        self.assertEqual(result,gate.lessons())
        self.assertFalse(result["automatic_activation"])
        self.assertEqual(result["proposals"][0]["samples"]["specific"]["accepted"],1)
        self.assertEqual(result["comparisons"][0]["recommendation"],"retain baseline")
        self.assertNotIn(self.row["person"],str(result))

    def test_review_token_rejects_edits_wrong_stage_and_repeat(self):
        status=self.check()
        for key,value in (("reviewer","unverified"),("confirm","wrong"),("stage","terms")):
            params=dict(reviewer="reviewer-1",confirm=status["fingerprint"],stage="outreach",decision="approve")
            params[key]=value
            with self.assertRaises(ValueError):
                self.check(**params)
        self.approve("outreach")
        with self.assertRaises(ValueError):
            self.approve("outreach")
        self.row["ask"]="a ferry docking function and matching sprite"
        self.write("prospect",self.row)
        self.assertEqual(self.check()["status"],"changed")
        with self.assertRaises(ValueError):
            self.check(stage="outreach",decision="approve",reviewer="reviewer-1",confirm=status["fingerprint"])

    def test_modified_packet_and_unused_action_cannot_be_credited(self):
        status=self.check()
        self.write("preview",{"subject":"Edited after review"})
        with self.assertRaisesRegex(ValueError,"packet"):
            self.check(stage="outreach",decision="approve",reviewer="reviewer-2",confirm=status["fingerprint"])
        self.approve("outreach")
        self.write("terms",{**self.terms, "applied_action":"inventory"})
        with self.assertRaisesRegex(ValueError,"action differs"):
            self.check()
        self.assertFalse(gate.lessons()["proposals"])

    def test_revoking_or_amending_an_earlier_decision_removes_credit(self):
        self.approve_all()
        self.terms["commercial_ref"]="new-scope"
        self.write("terms",self.terms)
        self.assertEqual(self.check()["status"],"changed")
        self.assertFalse(gate.lessons()["proposals"])
        self.approve("terms")
        self.assertEqual(self.check()["stage"],"final")
        self.approve("final")
        self.approve("outreach","revoke")
        self.assertFalse(gate.lessons()["proposals"])
        with self.assertRaises(ValueError):
            self.approve("outreach")

    def test_changes_requested_and_rejected_do_not_become_publisher_losses(self):
        self.approve("outreach","revise")
        self.assertEqual(self.check()["status"],"revise")
        self.assertFalse(gate.lessons()["proposals"])
        self.row["ask"]="one ferry routine and matching sprite"
        self.write("prospect",self.row)
        self.approve("outreach")
        self.approve("terms","reject")
        self.assertEqual(self.check()["status"],"reject")
        self.assertFalse(gate.lessons()["proposals"])

    def test_suppression_contact_provenance_and_simulation_block_approval(self):
        for fields in (dict(suppressed=True),dict(do_not_contact=True),dict(contact_reviewed=False),
                       dict(recipient_ref="other-route"),dict(job_title=""),dict(repo="forbidden")):
            self.write("prospect",{**self.row,**fields})
            with self.assertRaises(ValueError):
                self.check()
        self.write("prospect",self.row)
        self.write("coach",{**self.report,"namespace":"simulation"})
        with self.assertRaises(ValueError):
            self.check()

    def test_final_is_never_a_legal_or_technical_override(self):
        self.approve("outreach")
        self.approve("terms")
        for fields in (dict(simulation=True),dict(uses=["training"]),dict(authority=False),dict(executed=False),
                       dict(legal_entity="different"),dict(files=[])):
            self.write("manifest",{**self.manifest,**fields})
            with self.assertRaises(ValueError):
                self.check()
        self.write("manifest",self.manifest)
        for fields in (dict(revision="different"),dict(age_days=8),dict(technical_ref=None),dict(signed_day=None)):
            self.write("outcome",{**self.final,**fields})
            with self.assertRaises(ValueError):
                self.check()
        self.assertFalse(gate.lessons()["proposals"])

    def test_silence_excluded_and_confirmed_negative_retained(self):
        self.terms.update(qualified_quote_day=None, quote_ref=None,commercial_ref=None,entity_ref=None,reply_day=None)
        self.final.update(signed_day=None,accepted_day=None,reason="silence",legal_ref=None,technical_ref=None,revision=None)
        self.write("terms",self.terms)
        self.write("outcome",self.final)
        self.approve_all()
        self.assertFalse(gate.lessons()["proposals"])
        self.terms["reply_day"]=1
        self.final["reason"]="declined"
        self.write("terms",self.terms)
        self.write("outcome",self.final)
        self.approve("terms")
        self.approve("final")
        self.assertEqual(gate.lessons()["proposals"][0]["samples"]["specific"],{"observed":1,"accepted":0})

    def test_two_waves_confirm_one_change_and_revocation_holds_it(self):
        # Exercise the receipt format solely inside the patched temporary test root.
        for n in range(40):
            self.group=f"org-{n+1}"
            self.folder=gate.ROOT/self.group
            self.folder.mkdir(exist_ok=True)
            guided = n%2 == 1
            self.case["recipient_ref"]=self.row["recipient_ref"]=f"route-{n+1}"
            self.manifest["studio"]=self.row["studio"]=f"Fictional team {n+1}"
            self.manifest["legal_entity"]=self.row["legal_entity"]=f"Fictional entity {n+1}"
            self.row["domain"]=f"bay{n+1}.example.org"
            self.row["announcements"][0]["url"]=f"https://{self.row['domain']}/log"
            self.row["transcript"][0]["url"]=f"https://{self.row['domain']}/interview"
            self.row["announcements"][0]["author"]=self.row["studio"]
            self.write("case",{**self.case, "group":self.group, "wave":n//20+1,
                               "match":f"pair-{n//2+1}", "arm":"guided" if guided else "standard"})
            self.write("prospect",self.row)
            self.write("coach",self.report)
            self.write("manifest",self.manifest)
            self.write("terms",{**self.terms, "applied_action":"specific" if guided else "base"})
            self.write("outcome",self.final if guided else {**self.final,"accepted_day":None,"reason":"build"})
            self.approve_all()
        results=gate.lessons()
        self.assertEqual(results["comparisons"][0]["recommendation"],"specific")
        self.assertFalse(results["automatic_activation"])
        self.approve("final","revoke")
        self.assertEqual(gate.lessons()["comparisons"][0]["recommendation"],"retain baseline")
        self.write("prospect",{**self.row,"legal_entity":"Fictional entity 1"})
        report = gate.lessons()
        duplicates = {p["group"] for p in report["problems"] if "duplicate" in p["problem"]}
        self.assertEqual(duplicates,{"org-1","org-40"})
        self.assertFalse(duplicates & set(report["completed"]))

    def test_targeting_compares_current_independent_pages(self):
        self.write("case",{**self.case, "agent":"targeting","candidate":"strong"})
        records=[]
        for name,domain in ((self.row["studio"],self.row["domain"]),("Test peer","peer.example.org")):
            url="https://"+domain+"/news"
            records.append(dict(studio=name,game=self.row["game"],domain=domain,contact=url,source_contact=url,
                                evidence_date=clock.today().isoformat(), sources=[
                                    dict(label="replay trace",url=url),dict(label="input log",url=url+"2")]))
        records[1]["sources"][0]["label"]="studio news"
        records[1]["sources"][1]["label"]="licensing"
        self.write("shortlist",records)
        self.assertEqual(self.check()["stage"],"outreach")
        records[0]["evidence_date"]="2020-01-01"
        self.write("shortlist",records)
        with self.assertRaisesRegex(ValueError,"candidate"):
            self.check()

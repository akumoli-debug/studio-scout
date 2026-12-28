from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from studio import contracts, handoff, review, acceptance

class OfflineContracts(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result=contracts.run()
        cls.rows={r["case"]:r for r in cls.result["cases"]}

    def test_mock_counts(self):
        self.assertEqual(self.result["counts"],{"api.apollo.io":14,"api.github.com":2,"api.clay.com":5})
        self.assertEqual(self.result["network_attempts"],0)
        self.assertEqual(self.rows["optout"]["mocked_calls"],0)
        self.assertEqual(self.rows["empty"]["status"],"review_only")

    def test_holds(self):
        for name in ("invalid_key","quota","redirect","ambiguous","wrong_name","wrong_domain","wrong_role","automation","withdrawn"):
            with self.subTest(case=name):
                self.assertEqual(self.rows[name]["status"],"hold")
                self.assertEqual(self.rows[name]["mocked_calls"],1)
                self.assertEqual(self.rows[name]["clay_attempts"],0)

    def test_review_payloads(self):
        for name in ("business","partner"):
            r=self.rows[name]
            self.assertEqual(len(r["variants"]),2)
            self.assertEqual(r["payload"]["status"],"review_only")
            self.assertEqual(len(r["payload"]["source_urls"]),2)
            self.assertNotIn("castle",r["payload"]["body"])
            self.assertEqual("github.com" in str(r["payload"]),name=="partner")
            for variant in r["variants"]:
                self.assertEqual(len(variant["ledger"]),2)
                self.assertLess(len(variant["body"].split()),95)
                self.assertEqual(variant["body"].count("?"),1)
                self.assertTrue(all(x["clause"] in variant["body"] for x in variant["ledger"]))

    def test_no_automatic_retry(self):
        for name in ("timeout","duplicate"):
            self.assertTrue(self.rows[name]["duplicate_blocked"])
            self.assertEqual(self.rows[name]["clay_attempts"],1)
        self.assertFalse(self.rows["timeout"]["resolution"]["automatic_retry"])
        with TemporaryDirectory() as temp:
            review.write(Path(temp)/'draft01.json',{'status':'unknown'})
            handoff.resolve(temp,'draft01','abandon','audit01')
            with self.assertRaises(FileExistsError):
                handoff.resolve(temp,'draft01','confirmed_present','audit02')

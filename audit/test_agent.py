import unittest
from agent import audit, DEMO


class AuditTests(unittest.TestCase):
    def test_two_conflicts(self):
        checks = audit(DEMO)["checks"]
        self.assertEqual([x["expected"] for x in checks], ["运输中", 7])
        self.assertEqual([x["verdict"] for x in checks], ["冲突"] * 2)

    def test_match(self):
        self.assertEqual(audit("DEMO-1002已签收，7天内退货")["result"], "已核字段一致")

    def test_missing(self):
        self.assertEqual(audit("DEMO-9999运输中")["result"], "待复核")

    def test_ambiguous(self):
        for reply in ["尚未签收", "不是已签收", "谢谢", "DEMO-1001和DEMO-1002已签收"]:
            with self.subTest(reply=reply):
                self.assertEqual(audit(reply)["result"], "待复核")

    def test_model_disagreement(self):
        self.assertEqual(audit(DEMO, lambda _: {"days": 7})["result"], "待复核")

    def test_model_timeout(self):
        def timeout(_):
            raise TimeoutError()
        self.assertEqual(audit(DEMO, timeout)["result"], "待复核")

    def test_model_agreement(self):
        self.assertEqual(audit(DEMO, lambda _: {"days": 30, "status": "已签收"}), audit(DEMO))

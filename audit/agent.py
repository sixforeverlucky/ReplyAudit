"""Offline-first quality review for synthetic support replies."""
import argparse
import json
import os
import re
import urllib.request
from pathlib import Path

from pocketflow import Flow, Node

DATA = Path(__file__).resolve().parents[1] / "data"
DEMO = "订单 DEMO-1001 已签收，签收后 30 天内可退货。"


def records(name):
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8-sig"))


def extract(reply):
    """Optional local Ollama extraction. Only send synthetic replies."""
    prompt = ("从客服答复提取明示事实，返回 JSON 对象。键 status 为运输中或已签收，"
              "days 为退货期限整数。未提及或存在否定、歧义则省略。答复如下\n" + reply)
    body = dict(model=os.environ.get("AUDIT_MODEL", "qwen2.5:3b"),
                prompt=prompt, format="json", stream=False)
    request = urllib.request.Request("http://127.0.0.1:11434/api/generate",
                                     json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=60) as r:
        return json.loads(json.load(r)["response"])


def plan(reply, model=None):
    ids = set(re.findall(r"(?<![A-Za-z0-9_-])DEMO-[0-9]+(?![A-Za-z0-9_-])", reply))
    states = set(re.findall("运输中|已签收", reply))
    days = set(re.findall(r"(\d+)\s*天", reply)) if "退货" in reply else set()
    if len(ids) > 1 or len(states) > 1 or len(days) > 1 or re.search("未|不|非|否|没有|[?？]", reply):
        return []
    claims = {}
    if states:
        claims["status"] = states.pop()
    if days:
        claims["days"] = int(days.pop())
    if model:
        try:
            proposed = model(reply)
        except (OSError, ValueError, KeyError, TypeError):
            return []
        if (not isinstance(proposed, dict) or proposed != claims
                or ("days" in proposed and type(proposed["days"]) is not int)):
            return []
    return [(key, value, next(iter(ids), None)) for key, value in claims.items()]


class Decide(Node):
    def post(self, shared, prep, result):
        if not shared["pending"]:
            return "report"
        shared["claim"] = shared["pending"].pop(0)
        return shared["claim"][0]


class Check(Node):
    def prep(self, shared):
        return shared["claim"]

    def exec(self, claim):
        field, stated, order = claim
        if field == "status":
            expected = next((x["status"] for x in records("orders")
                             if x["orderId"] == order), None)
            source = order
        else:
            source = "POL-RET-01"
            policy = next((x["content"] for x in records("policies")
                           if x["id"] == source), "")
            match = re.search(r"签收后\s*(\d+)\s*天内申请退货", policy)
            expected = int(match[1]) if match else None
        verdict = "待复核" if expected is None else "一致" if stated == expected else "冲突"
        return dict(field=field, stated=stated, expected=expected, source=source, verdict=verdict)

    def post(self, shared, claim, result):
        shared["checks"].append(result)
        return "decide"


class Report(Node):
    def post(self, shared, prep, result):
        labels = {x["verdict"] for x in shared["checks"]}
        shared["result"] = ("发现冲突" if "冲突" in labels else
                            "已核字段一致" if labels == {"一致"} else "待复核")


def audit(reply, model=None):
    decide, check, report = Decide(), Check(), Report()
    decide - "status" >> check
    decide - "days" >> check
    check - "decide" >> decide
    decide - "report" >> report
    shared = dict(pending=plan(reply, model), checks=[])
    Flow(start=decide).run(shared)
    return dict(result=shared["result"], checks=shared["checks"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("reply", nargs="?", default=DEMO)
    parser.add_argument("--ollama", action="store_true")
    args = parser.parse_args()
    print(json.dumps(audit(args.reply, extract if args.ollama else None),
                     ensure_ascii=False, indent=2))


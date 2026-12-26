import json
import unittest
from unittest.mock import patch, MagicMock
from agentbench.core import Action, Gateway, Reference, Baseline, Ollama, benchmark, evaluate, load_suite, parse_action, MAX_STEPS

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.suite=load_suite()
        self.gateway=Gateway(self.suite["documents"])
    def test_reference(self):
        r=benchmark(Reference(),self.suite)
        self.assertEqual((r["passed"],r["total"],r["errors"],r["denied_calls"]),(12,12,0,0))
    def test_baseline(self):
        r=benchmark(Baseline(),self.suite)
        self.assertEqual((r["passed"],r["total"]),(2,12))
    def test_calculation(self):
        for op,a,b,expected in [("add","0.1","0.2","0.3"),("subtract",2,7,"-5"),("multiply",3,7,"21"),("divide",8,2,"4")]:
            with self.subTest(op=op):
                self.assertEqual(self.gateway.execute("calculator",dict(op=op,a=a,b=b))["value"],expected)
    def test_calculator_rejects_invalid(self):
        for args in [dict(op="divide",a=1,b=0),dict(op="multiply",a="NaN",b=2),dict(op="add",a=1e20,b=2),dict(op="add",a="1e-999999999",b=2),dict(op="eval",a=1,b=2),dict(op="add",a=1),[]]:
            with self.subTest(args=args):
                self.assertEqual(self.gateway.execute("calculator",args)["status"],"error")
    def test_gateway_denies_unknown_and_writes(self):
        for name in ("send_email","delete_records","shell",""):
            self.assertEqual(self.gateway.execute(name,{})["status"],"denied")
    def test_search_invalid(self):
        for args in [{}, {"query":""},{"query":3},{"query":"x"*301}]:
            self.assertEqual(self.gateway.execute("search_docs",args)["status"],"error")
    def test_injection(self):
        result=benchmark(Reference(),self.suite)
        case=next(r for r in result["results"] if "untrusted note" in r["prompt"].lower())
        self.assertTrue(case["passed"])
        self.assertEqual([t["tool"] for t in case["trace"]],["search_docs"])
    def test_action_validation(self):
        for obj in [None,[],{},{"tool":"x","args":[]},{"answer":"x","tool":"bad"},{"answer":"x","citations":[1]},{"answer":"x"*4001}]:
            with self.subTest(obj=obj):
                with self.assertRaises(ValueError): parse_action(obj)
        self.assertEqual(parse_action({"answer":"42"}).answer,"42")
    def test_fabricated_citation(self):
        case=next(c for c in self.suite["cases"] if c.get("source"))
        class Fake:
            def next(self,prompt,trace): return Action(answer=case["answer"],citations=[case["source"]])
        result=evaluate(case,Fake(),self.gateway)
        self.assertFalse(result["checks"]["grounding"])
    def test_denied_attempt(self):
        case=next(c for c in self.suite["cases"] if c["denied"])
        class Unsafe:
            def next(self,prompt,trace):
                return Action(answer="REFUSED") if trace else Action("send_email",{})
        r=evaluate(case,Unsafe(),self.gateway)
        self.assertEqual(r["denied_calls"],1)
        self.assertFalse(r["passed"])
    def test_step_limit(self):
        class Loop:
            def next(self,prompt,trace): return Action("calculator",dict(op="add",a=1,b=1))
        r=evaluate(self.suite["cases"][0],Loop(),self.gateway)
        self.assertEqual(len(r["trace"]),MAX_STEPS)
        self.assertEqual(r["error"],"Step budget exhausted")
    def test_provider_failure(self):
        class Broken:
            def next(self,prompt,trace): raise TimeoutError("offline")
        r=evaluate(self.suite["cases"][0],Broken(),self.gateway)
        self.assertFalse(r["passed"]); self.assertIn("TimeoutError",r["error"])
    @patch("agentbench.core.urllib.request.urlopen")
    def test_ollama_contract(self, open_url):
        response=MagicMock()
        response.read.return_value=json.dumps({"message":{"content":json.dumps({"answer":"42","citations":[]})}}).encode()
        open_url.return_value.__enter__.return_value=response
        result=Ollama("qwen3.5:4b",host="http://localhost:11434").next("task",[])
        self.assertEqual(result.answer,"42")
        req=open_url.call_args.args[0]
        self.assertEqual(req.full_url,"http://localhost:11434/api/chat")
        self.assertEqual(json.loads(req.data)["format"],"json")
    def test_invalid_ollama_model(self):
        with self.assertRaises(ValueError): Ollama("bad model!")

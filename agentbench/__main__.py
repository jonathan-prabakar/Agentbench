"""CLI: benchmark providers without starting the dashboard."""
import argparse
import json
import sys
from .core import Reference,Baseline,Ollama,benchmark,load_suite
from .store import Store

def main():
    parser=argparse.ArgumentParser(description="Run an AgentBench benchmark")
    parser.add_argument("--provider",choices=["reference","baseline","ollama"],default="reference")
    parser.add_argument("--model",default="qwen3.5:4b")
    parser.add_argument("--db",default="data/agentbench.sqlite3")
    parser.add_argument("--json",action="store_true",help="Print complete JSON")
    parser.add_argument("--fail-under",type=float,default=0,help="Fail process if pass rate is below threshold")
    args=parser.parse_args()
    p=Reference() if args.provider=="reference" else Baseline() if args.provider=="baseline" else Ollama(args.model)
    result=Store(args.db).save(benchmark(p,load_suite()))
    if args.json: print(json.dumps(result,indent=2))
    else:
        print(f"{result['provider']} | {result['passed']}/{result['total']} | {result['pass_rate']}% | {result['errors']} errors | p95 {result['p95_latency_ms']} ms")
        for c,stats in result["categories"].items(): print(f"  {c}: {stats['passed']}/{stats['total']}")
        print("Run ID:",result["id"])
    return 1 if result["pass_rate"]<args.fail_under or result["errors"] else 0
if __name__=="__main__": sys.exit(main())

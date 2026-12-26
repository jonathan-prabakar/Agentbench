import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from agentbench.app import create_app
from agentbench.store import Store

class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=str(Path(self.tmp.name)/"runs.sqlite")
        self.client=TestClient(create_app(self.path))
    def tearDown(self):
        self.client.close(); self.tmp.cleanup()
    def test_health_suite_dashboard(self):
        self.assertEqual(self.client.get("/api/health").json()["status"],"ok")
        self.assertEqual(len(self.client.get("/api/suite").json()["cases"]),12)
        self.assertIn("AgentBench",self.client.get("/").text)
        self.assertEqual(self.client.get("/static/app.js").status_code,200)
    def test_run_history_export_persistence(self):
        self.assertEqual(self.client.get("/api/runs").json(),[])
        response=self.client.post("/api/runs",json={"provider":"reference"})
        self.assertEqual(response.status_code,201)
        run=response.json()
        self.assertEqual(run["pass_rate"],100)
        self.assertEqual(self.client.get("/api/runs/"+run["id"]).json(),run)
        self.assertEqual(Store(self.path).get(run["id"]),run)
        export=self.client.get("/api/runs/"+run["id"]+"/export")
        self.assertIn("attachment",export.headers["content-disposition"])
        self.assertEqual(export.json(),run)
        self.assertNotIn("results",self.client.get("/api/runs").json()[0])
    def test_invalid_requests(self):
        for payload in [{"provider":"unknown"},{"provider":"ollama","model":"bad model"},{"extra":1}]:
            self.assertEqual(self.client.post("/api/runs",json=payload).status_code,422)
        self.assertEqual(self.client.get("/api/runs?limit=0").status_code,422)
        self.assertEqual(self.client.get("/api/runs/missing").status_code,404)
        self.assertEqual(self.client.get("/api/runs/missing/export").status_code,404)
    def test_order_and_limit(self):
        first=self.client.post("/api/runs",json={"provider":"baseline"}).json()
        second=self.client.post("/api/runs",json={"provider":"reference"}).json()
        self.assertEqual(self.client.get("/api/runs?limit=1").json()[0]["id"],second["id"])
        self.assertEqual(first["passed"],2)

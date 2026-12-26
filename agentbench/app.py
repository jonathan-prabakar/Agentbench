"""HTTP API and local dashboard."""
from __future__ import annotations
import os
import threading
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict
from .core import Reference, Baseline, Ollama, benchmark, load_suite
from .store import Store

class RunRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")
    provider:Literal["reference","baseline","ollama"]="reference"
    model:str=Field(default="qwen3.5:4b",min_length=1,max_length=100)

def create_app(db_path:str|None=None)->FastAPI:
    app=FastAPI(title="AgentBench",version="1.0.0",description="Local agent reliability evaluation")
    store=Store(db_path or os.environ.get("AGENTBENCH_DB","data/agentbench.sqlite3"))
    suite=load_suite()
    lock=threading.Lock()
    static=Path(__file__).resolve().parent/"static"
    app.mount("/static",StaticFiles(directory=static),name="static")
    @app.get("/",include_in_schema=False)
    def index(): return FileResponse(static/"index.html")
    @app.get("/api/health")
    def health(): return {"status":"ok","suite":suite["name"]}
    @app.get("/api/suite")
    def get_suite(): return {"name":suite["name"],"description":suite["description"],"cases":suite["cases"]}
    @app.get("/api/runs")
    def list_runs(limit:int=Query(50,ge=1,le=100)): return store.list(limit)
    @app.get("/api/runs/{run_id}")
    def get_run(run_id:str):
        run=store.get(run_id)
        if run is None: raise HTTPException(404,"Run not found")
        return run
    @app.get("/api/runs/{run_id}/export")
    def export(run_id:str):
        run=store.get(run_id)
        if run is None: raise HTTPException(404,"Run not found")
        return JSONResponse(run,headers={"Content-Disposition":f'attachment; filename="agentbench-{run_id}.json"'})
    @app.post("/api/runs",status_code=201)
    def run(req:RunRequest):
        if not lock.acquire(blocking=False): raise HTTPException(409,"A benchmark is already running")
        try:
            try:
                provider=Reference() if req.provider=="reference" else Baseline() if req.provider=="baseline" else Ollama(req.model)
            except ValueError as exc: raise HTTPException(422,str(exc)) from exc
            return store.save(benchmark(provider,suite))
        finally: lock.release()
    return app

app=create_app()

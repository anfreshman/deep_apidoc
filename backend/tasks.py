import json
import os
from datetime import datetime
from sqlalchemy.orm import Session
from .db import SessionLocal
from .models import Job, Api, Field, Graph, Analysis
from .config import OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL
from .repo import clone_repo

def set_job_status(db: Session, job: Job, status: str, progress: int, error: str | None = None, stage: str | None = None):
    job.status = status
    job.progress_int = progress
    job.error_text = error
    if stage:
        job.stage = stage
    job.updated_at = datetime.utcnow()
    db.add(job)
    db.commit()
    db.refresh(job)

def simple_detect_apis(source_dir: str) -> list[dict]:
    results = []
    for root, _, files in os.walk(source_dir):
        for f in files:
            p = os.path.join(root, f)
            try:
                if f.endswith(".py"):
                    with open(p, "r", encoding="utf-8", errors="ignore") as fh:
                        t = fh.read()
                    if "FastAPI(" in t:
                        for line in t.splitlines():
                            if "@app.get(" in line or "@app.post(" in line or "@router.get(" in line or "@router.post(" in line:
                                path = line.split("(")[1].split(")")[0].strip("\"' ")
                                method = "GET" if ".get(" in line else "POST"
                                results.append({"module": f, "path": path, "method": method})
                if f.endswith(".js") or f.endswith(".ts"):
                    with open(p, "r", encoding="utf-8", errors="ignore") as fh:
                        t = fh.read()
                    if "express()" in t or "Router()" in t:
                        for line in t.splitlines():
                            if ".get(" in line or ".post(" in line:
                                seg = line.split("(")
                                if len(seg) > 1:
                                    path = seg[1].split(",")[0].strip("\"' ")
                                    method = "GET" if ".get(" in line else "POST"
                                    results.append({"module": f, "path": path, "method": method})
            except Exception:
                continue
    return results

def build_simple_fields(api: Api) -> tuple[list[Field], list[Field]]:
    req = [Field(api_id=api.id, name="body", direction="in", type="unknown")] 
    res = [Field(api_id=api.id, name="result", direction="out", type="unknown")]
    return req, res

def build_simple_graph(api: Api, field: Field) -> Graph:
    nodes = [
        {"id": "param", "label": field.name},
        {"id": "source", "label": "源/下游"},
        {"id": "process", "label": "处理"},
        {"id": "return", "label": "返回"}
    ]
    edges = [
        {"from": "param", "to": "process"},
        {"from": "source", "to": "process"},
        {"from": "process", "to": "return"}
    ]
    return Graph(api_id=api.id, field_id=field.id, nodes_json=json.dumps(nodes), edges_json=json.dumps(edges))

def llm_initial_description(prompt: str) -> str:
    try:
        if not OPENAI_API_KEY:
            return prompt
        from openai import OpenAI
        client = OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_BASE_URL or None)
        r = client.chat.completions.create(model=OPENAI_MODEL, messages=[{"role":"system","content":"你是资深后端与数据流分析专家，请用简洁中文生成字段的用途、来源与处理的说明。"},{"role":"user","content":prompt}], temperature=0.2)
        c = r.choices[0].message.content or ""
        return c.strip() or prompt
    except Exception:
        return prompt

def llm_validation_description(input_text: str) -> str:
    try:
        if not OPENAI_API_KEY:
            return input_text
        from openai import OpenAI
        client = OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_BASE_URL or None)
        r = client.chat.completions.create(model=OPENAI_MODEL, messages=[{"role":"system","content":"你是严谨的技术审校专家，请检查描述是否有错误或遗漏，并在必要时更正，使其准确无误。"},{"role":"user","content":input_text}], temperature=0.1)
        c = r.choices[0].message.content or ""
        return c.strip() or input_text
    except Exception:
        return input_text

def run_generation(job_id: int, project_id: int, project_repo_url: str, access_token: str | None, branch: str):
    db = SessionLocal()
    try:
        job = db.get(Job, job_id)
        if not job:
            return
        set_job_status(db, job, "running", 5, stage="fetch")
        source_dir = clone_repo(project_id, project_repo_url, branch, access_token)
        set_job_status(db, job, "running", 20, stage="index")
        detected = simple_detect_apis(source_dir)
        set_job_status(db, job, "running", 50, stage="analyze")
        total = len(detected) or 1
        for i, item in enumerate(detected):
            api = Api(project_id=project_id, module=item.get("module"), path=item.get("path"), method=item.get("method"), summary=None)
            db.add(api)
            db.commit()
            db.refresh(api)
            req, res = build_simple_fields(api)
            for f in req + res:
                context = f"API: {api.method} {api.path} 模块: {api.module or 'root'} 字段: {f.name} 方向: {f.direction}. 用简洁中文说明该字段的来源/处理/去向，若过于简单则仅文字描述。"
                desc1 = llm_initial_description(context)
                set_job_status(db, job, job.status, min(95, 50 + int(45 * (i + 0.5) / total)), stage="llm_initial")
                desc2 = llm_validation_description(desc1)
                f.description = desc2
                db.add(f)
                db.commit()
                db.refresh(f)
                g = build_simple_graph(api, f)
                db.add(g)
                db.commit()
                db.refresh(g)
            a1 = Analysis(api_id=api.id, pass_type="initial", model_name="LLM", version="v1")
            db.add(a1)
            db.commit()
            a2 = Analysis(api_id=api.id, pass_type="validation", model_name="LLM", version="v1")
            db.add(a2)
            db.commit()
            set_job_status(db, job, job.status, min(95, 50 + int(45 * (i + 1) / total)), stage="llm_validate")
        set_job_status(db, job, "done", 100, stage="persist")
    finally:
        db.close()
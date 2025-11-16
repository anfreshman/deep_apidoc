from fastapi import FastAPI, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List
from .db import Base, engine, SessionLocal, init_db
from .models import Project, Branch, Job, Api, Field, Graph
from .schemas import ProjectCreate, ProjectOut, BranchOut, JobOut, GenerateRequest, ApiOut, ApiDetailOut, NavigationItem, FieldOut, GraphOut
from .repo import list_remote_branches
from .tasks import run_generation, set_job_status

init_db()

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/projects", response_model=ProjectOut)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db)):
    p = Project(name=payload.name, repo_url=payload.repo_url)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p

@app.get("/projects", response_model=List[ProjectOut])
def list_projects(db: Session = Depends(get_db)):
    return db.query(Project).order_by(Project.id.desc()).all()

@app.get("/projects/{project_id}/branches", response_model=List[BranchOut])
def get_branches(project_id: int, access_token: str | None = None, db: Session = Depends(get_db)):
    p = db.get(Project, project_id)
    if not p:
        return []
    names = list_remote_branches(p.repo_url, access_token)
    out = []
    for n in names:
        out.append(BranchOut(name=n))
    return out

@app.post("/projects/{project_id}/generate", response_model=JobOut)
def generate(project_id: int, payload: GenerateRequest, bg: BackgroundTasks, db: Session = Depends(get_db)):
    p = db.get(Project, project_id)
    if not p:
        return JobOut(id=0, status="failed", progress_int=0)
    j = Job(project_id=project_id, branch=payload.branch, status="pending", progress_int=0)
    db.add(j)
    db.commit()
    db.refresh(j)
    set_job_status(db, j, "pending", 1, stage="queued")
    bg.add_task(run_generation, j.id, p.id, p.repo_url, payload.access_token, payload.branch)
    return JobOut(id=j.id, status=j.status, progress_int=j.progress_int, error_text=j.error_text, stage=j.stage)

@app.get("/projects/{project_id}/progress", response_model=JobOut)
def progress(project_id: int, db: Session = Depends(get_db)):
    j = db.query(Job).filter(Job.project_id == project_id).order_by(Job.id.desc()).first()
    if not j:
        return JobOut(id=0, status="pending", progress_int=0)
    return JobOut(id=j.id, status=j.status, progress_int=j.progress_int, error_text=j.error_text, stage=j.stage)

@app.get("/jobs/{job_id}", response_model=JobOut)
def job_detail(job_id: int, db: Session = Depends(get_db)):
    j = db.get(Job, job_id)
    if not j:
        return JobOut(id=0, status="pending", progress_int=0)
    return JobOut(id=j.id, status=j.status, progress_int=j.progress_int, error_text=j.error_text, stage=j.stage)

@app.get("/projects/{project_id}/navigation", response_model=List[NavigationItem])
def navigation(project_id: int, db: Session = Depends(get_db)):
    apis = db.query(Api).filter(Api.project_id == project_id).all()
    buckets = {}
    for a in apis:
        k = a.module or "root"
        buckets.setdefault(k, []).append(a)
    out = []
    for m, arr in buckets.items():
        out.append(NavigationItem(module=m, apis=[ApiOut(id=x.id, module=x.module, path=x.path, method=x.method, summary=x.summary) for x in arr]))
    return out

@app.get("/projects/{project_id}/apis/{api_id}", response_model=ApiDetailOut)
def api_detail(project_id: int, api_id: int, db: Session = Depends(get_db)):
    a = db.get(Api, api_id)
    if not a:
        return ApiDetailOut(api=ApiOut(id=0, module="", path="", method=""), request_fields=[], response_fields=[])
    fields = db.query(Field).filter(Field.api_id == api_id).all()
    req = [FieldOut(id=f.id, name=f.name, direction="in", type=f.type, description=f.description) for f in fields if f.direction == "in"]
    res = [FieldOut(id=f.id, name=f.name, direction="out", type=f.type, description=f.description) for f in fields if f.direction == "out"]
    return ApiDetailOut(api=ApiOut(id=a.id, module=a.module, path=a.path, method=a.method, summary=a.summary), request_fields=req, response_fields=res)

@app.get("/projects/{project_id}/apis/{api_id}/fields/{field_id}", response_model=GraphOut)
def field_graph(project_id: int, api_id: int, field_id: int, db: Session = Depends(get_db)):
    g = db.query(Graph).filter(Graph.api_id == api_id, Graph.field_id == field_id).first()
    if not g:
        return GraphOut(nodes=[], edges=[])
    return GraphOut(nodes=json_loads_or_default(g.nodes_json), edges=json_loads_or_default(g.edges_json))

def json_loads_or_default(s: str):
    try:
        import json
        return json.loads(s)
    except Exception:
        return []
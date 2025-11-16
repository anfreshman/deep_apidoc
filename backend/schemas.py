from pydantic import BaseModel
from typing import List, Optional, Literal

class ProjectCreate(BaseModel):
    name: str
    repo_url: str
    access_token: Optional[str] = None

class ProjectOut(BaseModel):
    id: int
    name: str
    repo_url: str
    class Config:
        from_attributes = True

class BranchOut(BaseModel):
    name: str
    last_commit_sha: Optional[str] = None

class JobOut(BaseModel):
    id: int
    status: str
    progress_int: int
    error_text: Optional[str] = None
    stage: Optional[str] = None

class GenerateRequest(BaseModel):
    branch: str
    modules: Optional[List[str]] = None
    access_token: Optional[str] = None

class ApiOut(BaseModel):
    id: int
    module: Optional[str]
    path: str
    method: str
    summary: Optional[str] = None

class FieldOut(BaseModel):
    id: int
    name: str
    direction: Literal["in","out"]
    type: Optional[str] = None
    description: Optional[str] = None

class GraphOut(BaseModel):
    nodes: List[dict]
    edges: List[dict]

class ApiDetailOut(BaseModel):
    api: ApiOut
    request_fields: List[FieldOut]
    response_fields: List[FieldOut]

class NavigationItem(BaseModel):
    module: str
    apis: List[ApiOut]
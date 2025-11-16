from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from .db import Base

class Project(Base):
    __tablename__ = "projects"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    repo_url = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    jobs = relationship("Job", back_populates="project", cascade="all, delete-orphan")
    apis = relationship("Api", back_populates="project", cascade="all, delete-orphan")

class Branch(Base):
    __tablename__ = "branches"
    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    name = Column(String(255), nullable=False)
    last_commit_sha = Column(String(64))
    project = relationship("Project")

class Job(Base):
    __tablename__ = "jobs"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"))
    branch = Column(String(255), nullable=False)
    status = Column(String(32), default="pending")
    progress_int = Column(Integer, default=0)
    stage = Column(String(64))
    error_text = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)
    project = relationship("Project", back_populates="jobs")

class Api(Base):
    __tablename__ = "apis"
    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    module = Column(String(255))
    path = Column(String(512), index=True)
    method = Column(String(16))
    summary = Column(Text)
    project = relationship("Project", back_populates="apis")
    fields = relationship("Field", back_populates="api", cascade="all, delete-orphan")

class Field(Base):
    __tablename__ = "fields"
    id = Column(Integer, primary_key=True)
    api_id = Column(Integer, ForeignKey("apis.id", ondelete="CASCADE"), index=True)
    name = Column(String(255))
    direction = Column(String(8))
    type = Column(String(255))
    description = Column(Text)
    graph_id = Column(Integer, ForeignKey("graphs.id", ondelete="SET NULL"), nullable=True)
    api = relationship("Api", back_populates="fields")

class Graph(Base):
    __tablename__ = "graphs"
    id = Column(Integer, primary_key=True)
    api_id = Column(Integer, ForeignKey("apis.id", ondelete="CASCADE"), index=True)
    field_id = Column(Integer, ForeignKey("fields.id", ondelete="SET NULL"), nullable=True)
    nodes_json = Column(Text)
    edges_json = Column(Text)

class Analysis(Base):
    __tablename__ = "analyses"
    id = Column(Integer, primary_key=True)
    api_id = Column(Integer, ForeignKey("apis.id", ondelete="CASCADE"), index=True)
    pass_type = Column(String(16))
    model_name = Column(String(128))
    version = Column(String(64))
    created_at = Column(DateTime, default=datetime.utcnow)
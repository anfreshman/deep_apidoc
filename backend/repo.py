import os
import subprocess
from typing import List
from .config import WORKSPACE_DIR

def ensure_workspace() -> str:
    if not os.path.exists(WORKSPACE_DIR):
        os.makedirs(WORKSPACE_DIR, exist_ok=True)
    return WORKSPACE_DIR

def list_remote_branches(repo_url: str, access_token: str | None = None) -> List[str]:
    url = repo_url
    if access_token and "@" not in repo_url and repo_url.startswith("https://"):
        parts = repo_url.split("https://", 1)[1]
        url = f"https://{access_token}@{parts}"
    result = subprocess.run(["git", "ls-remote", "--heads", url], capture_output=True, text=True)
    lines = result.stdout.strip().splitlines()
    return [l.split("refs/heads/")[-1] for l in lines if "refs/heads/" in l]

def clone_repo(project_id: int, repo_url: str, branch: str, access_token: str | None = None) -> str:
    ws = ensure_workspace()
    target = os.path.join(ws, f"project_{project_id}")
    if not os.path.exists(target):
        subprocess.run(["git", "init", target], check=True)
    url = repo_url
    if access_token and "@" not in repo_url and repo_url.startswith("https://"):
        parts = repo_url.split("https://", 1)[1]
        url = f"https://{access_token}@{parts}"
    subprocess.run(["git", "-C", target, "remote", "remove", "origin"], capture_output=True)
    subprocess.run(["git", "-C", target, "remote", "add", "origin", url], check=True)
    subprocess.run(["git", "-C", target, "fetch", "--depth", "1", "origin", branch], check=True)
    subprocess.run(["git", "-C", target, "checkout", "-f", "FETCH_HEAD"], check=True)
    return target
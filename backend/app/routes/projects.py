"""Projects + deployments + env vars."""
import asyncio
import random
from fastapi import APIRouter, Depends, HTTPException
from ..auth import get_current_user, new_id, utcnow_iso
from ..db import get_db
from ..schemas import ProjectCreate, ProjectUpdate, EnvVarIn
from ..services.mock_engine import generate_deployment_logs, FRAMEWORKS

router = APIRouter(tags=["projects"])


def _public_project(p: dict) -> dict:
    p.pop("_id", None)
    return p


async def _create_deployment(db, project: dict, status: str = "building", trigger: str = "manual"):
    short_sha = new_id().split("-")[0][:7]
    deployment = {
        "id": new_id(),
        "project_id": project["id"],
        "user_id": project["user_id"],
        "status": status,
        "commit_sha": short_sha,
        "commit_message": random.choice([
            "feat: add new pricing tier", "fix: resolve hydration mismatch",
            "chore: bump dependencies", "feat: ship dark mode toggle",
            "refactor: split auth context", "perf: cache landing assets",
        ]),
        "branch": project.get("branch", "main"),
        "framework": project["framework"],
        "build_command": project["build_command"],
        "trigger": trigger,
        "duration_sec": random.randint(18, 240),
        "url": f"https://{project['slug']}-{short_sha}.deploydock.app",
        "logs": generate_deployment_logs(project.get("repo_url", "github.com/demo/repo"),
                                         project["framework"], project["build_command"], status),
        "created_at": utcnow_iso(),
    }
    await db.deployments.insert_one(deployment)
    await db.projects.update_one(
        {"id": project["id"]},
        {"$set": {"latest_deployment_id": deployment["id"], "latest_status": status,
                  "last_deployed_at": utcnow_iso()}},
    )
    # notification
    if status in ("success", "failed"):
        await db.notifications.insert_one({
            "id": new_id(),
            "user_id": project["user_id"],
            "type": "deployment",
            "title": f"Deployment {status}",
            "body": f"{project['name']} ({short_sha}) {status}",
            "read": False,
            "icon": "rocket" if status == "success" else "alert",
            "created_at": utcnow_iso(),
        })
    return deployment


async def _simulate_deploy_progress(project_id: str, deployment_id: str):
    """Async background task: building -> success after ~6s."""
    await asyncio.sleep(6)
    db = get_db()
    final = random.choices(["success", "failed"], weights=[85, 15])[0]
    await db.deployments.update_one({"id": deployment_id}, {"$set": {"status": final}})
    await db.projects.update_one({"id": project_id}, {"$set": {"latest_status": final}})


@router.get("/projects")
async def list_projects(user: dict = Depends(get_current_user)):
    db = get_db()
    items = await db.projects.find({"user_id": user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(200)
    return items


@router.post("/projects")
async def create_project(payload: ProjectCreate, user: dict = Depends(get_current_user)):
    db = get_db()
    if payload.framework not in FRAMEWORKS:
        # accept any non-empty framework
        pass
    slug = "".join(c for c in payload.name.lower() if c.isalnum() or c == "-")[:32] or new_id()[:8]
    project = {
        "id": new_id(),
        "user_id": user["id"],
        "name": payload.name,
        "slug": slug,
        "framework": payload.framework,
        "repo_url": payload.repo_url or "",
        "branch": payload.branch,
        "build_command": payload.build_command,
        "install_command": payload.install_command,
        "output_dir": payload.output_dir,
        "env_vars": [{"id": new_id(), "key": e.key, "value": e.value} for e in payload.env_vars],
        "primary_domain": f"{slug}.deploydock.app",
        "latest_status": "queued",
        "created_at": utcnow_iso(),
    }
    await db.projects.insert_one(project)
    deployment = await _create_deployment(db, project, status="building", trigger="initial")
    asyncio.create_task(_simulate_deploy_progress(project["id"], deployment["id"]))
    await db.activity_logs.insert_one({
        "id": new_id(), "user_id": user["id"], "action": "project.create",
        "target": project["name"], "created_at": utcnow_iso(),
    })
    return {"project": _public_project(project), "deployment_id": deployment["id"]}


@router.get("/projects/{project_id}")
async def get_project(project_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    p = await db.projects.find_one({"id": project_id, "user_id": user["id"]}, {"_id": 0})
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    return p


@router.patch("/projects/{project_id}")
async def update_project(project_id: str, payload: ProjectUpdate, user: dict = Depends(get_current_user)):
    db = get_db()
    update = {k: v for k, v in payload.model_dump(exclude_none=True).items()}
    if not update:
        raise HTTPException(status_code=400, detail="Nothing to update")
    res = await db.projects.update_one({"id": project_id, "user_id": user["id"]}, {"$set": update})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Project not found")
    p = await db.projects.find_one({"id": project_id}, {"_id": 0})
    return p


@router.delete("/projects/{project_id}")
async def delete_project(project_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    res = await db.projects.delete_one({"id": project_id, "user_id": user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Project not found")
    await db.deployments.delete_many({"project_id": project_id})
    return {"ok": True}


# ----- Deployments -----
@router.get("/projects/{project_id}/deployments")
async def project_deployments(project_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    items = await db.deployments.find(
        {"project_id": project_id, "user_id": user["id"]}, {"_id": 0, "logs": 0}
    ).sort("created_at", -1).to_list(100)
    return items


@router.get("/deployments")
async def all_deployments(user: dict = Depends(get_current_user), limit: int = 50):
    db = get_db()
    items = await db.deployments.find({"user_id": user["id"]}, {"_id": 0, "logs": 0}).sort("created_at", -1).to_list(limit)
    return items


@router.get("/deployments/{deployment_id}")
async def deployment_detail(deployment_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    d = await db.deployments.find_one({"id": deployment_id, "user_id": user["id"]}, {"_id": 0})
    if not d:
        raise HTTPException(status_code=404, detail="Deployment not found")
    return d


@router.post("/projects/{project_id}/redeploy")
async def redeploy(project_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    project = await db.projects.find_one({"id": project_id, "user_id": user["id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    deployment = await _create_deployment(db, project, status="building", trigger="redeploy")
    asyncio.create_task(_simulate_deploy_progress(project_id, deployment["id"]))
    return {"deployment_id": deployment["id"]}


@router.post("/deployments/{deployment_id}/rollback")
async def rollback(deployment_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    d = await db.deployments.find_one({"id": deployment_id, "user_id": user["id"]})
    if not d:
        raise HTTPException(status_code=404, detail="Deployment not found")
    project = await db.projects.find_one({"id": d["project_id"]})
    new_dep = await _create_deployment(get_db(), project, status="success", trigger=f"rollback:{d['commit_sha']}")
    return {"deployment_id": new_dep["id"]}


# ----- Env vars -----
@router.post("/projects/{project_id}/env")
async def add_env(project_id: str, payload: EnvVarIn, user: dict = Depends(get_current_user)):
    db = get_db()
    new_var = {"id": new_id(), "key": payload.key, "value": payload.value}
    res = await db.projects.update_one(
        {"id": project_id, "user_id": user["id"]},
        {"$push": {"env_vars": new_var}},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Project not found")
    return new_var


@router.delete("/projects/{project_id}/env/{env_id}")
async def delete_env(project_id: str, env_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    await db.projects.update_one(
        {"id": project_id, "user_id": user["id"]},
        {"$pull": {"env_vars": {"id": env_id}}},
    )
    return {"ok": True}

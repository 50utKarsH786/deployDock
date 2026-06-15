"""Auth routes: register, login, logout, me, refresh, forgot/reset password."""
from datetime import datetime, timezone, timedelta
import os
from fastapi import APIRouter, Response, Request, HTTPException, Depends
import jwt

from ..auth import (
    hash_password, verify_password, create_access_token, create_refresh_token,
    set_auth_cookies, clear_auth_cookies, get_current_user, new_id, utcnow_iso,
    generate_session_token, JWT_ALGORITHM, _secret,
)
from ..db import get_db
from ..schemas import RegisterIn, LoginIn, ForgotPasswordIn, ResetPasswordIn

router = APIRouter(prefix="/auth", tags=["auth"])


def _public_user(u: dict) -> dict:
    return {
        "id": u["id"],
        "email": u["email"],
        "name": u.get("name", ""),
        "role": u.get("role", "user"),
        "avatar_url": u.get("avatar_url"),
        "plan_id": u.get("plan_id", "free"),
        "created_at": u.get("created_at"),
    }


@router.post("/register")
async def register(payload: RegisterIn, response: Response):
    db = get_db()
    email = payload.email.lower().strip()
    if await db.users.find_one({"email": email}):
        raise HTTPException(status_code=400, detail="Email already registered")
    user = {
        "id": new_id(),
        "email": email,
        "name": payload.name.strip(),
        "password_hash": hash_password(payload.password),
        "role": "user",
        "plan_id": "free",
        "avatar_url": None,
        "auth_provider": "local",
        "created_at": utcnow_iso(),
    }
    await db.users.insert_one(user)
    # bootstrap subscription
    await db.subscriptions.insert_one({
        "id": new_id(), "user_id": user["id"], "plan_id": "free",
        "status": "active", "started_at": utcnow_iso(), "renews_at": None,
    })
    access = create_access_token(user["id"], user["email"], user["role"])
    refresh = create_refresh_token(user["id"])
    set_auth_cookies(response, access, refresh)
    return {"user": _public_user(user), "access_token": access}


@router.post("/login")
async def login(payload: LoginIn, response: Response):
    db = get_db()
    email = payload.email.lower().strip()
    user = await db.users.find_one({"email": email})
    if not user or not user.get("password_hash") or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    access = create_access_token(user["id"], user["email"], user.get("role", "user"))
    refresh = create_refresh_token(user["id"])
    set_auth_cookies(response, access, refresh)
    return {"user": _public_user(user), "access_token": access}


@router.post("/logout")
async def logout(response: Response):
    clear_auth_cookies(response)
    return {"ok": True}


@router.get("/me")
async def me(user: dict = Depends(get_current_user)):
    return _public_user(user)


@router.post("/refresh")
async def refresh_token(request: Request, response: Response):
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(status_code=401, detail="No refresh token")
    try:
        payload = jwt.decode(token, _secret(), algorithms=[JWT_ALGORITHM])
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token type")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    db = get_db()
    user = await db.users.find_one({"id": payload["sub"]})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    new_access = create_access_token(user["id"], user["email"], user.get("role", "user"))
    new_refresh = create_refresh_token(user["id"])
    set_auth_cookies(response, new_access, new_refresh)
    return {"ok": True}


@router.post("/forgot-password")
async def forgot_password(payload: ForgotPasswordIn):
    db = get_db()
    email = payload.email.lower().strip()
    user = await db.users.find_one({"email": email})
    # always return ok to avoid email enumeration
    if user:
        token = generate_session_token()
        await db.password_reset_tokens.insert_one({
            "id": new_id(),
            "user_id": user["id"],
            "token": token,
            "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
            "used": False,
            "created_at": utcnow_iso(),
        })
        # In production this would be emailed. For demo we expose it.
        return {"ok": True, "demo_reset_token": token}
    return {"ok": True}


@router.post("/reset-password")
async def reset_password(payload: ResetPasswordIn):
    db = get_db()
    rec = await db.password_reset_tokens.find_one({"token": payload.token, "used": False})
    if not rec:
        raise HTTPException(status_code=400, detail="Invalid or expired token")
    expires_at = datetime.fromisoformat(rec["expires_at"])
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Token expired")
    await db.users.update_one(
        {"id": rec["user_id"]},
        {"$set": {"password_hash": hash_password(payload.new_password)}},
    )
    await db.password_reset_tokens.update_one({"id": rec["id"]}, {"$set": {"used": True}})
    return {"ok": True}


# ----- Emergent Google Auth (session-id flow) -----
@router.post("/google/session")
async def google_session(request: Request, response: Response):
    """Receive an Emergent session_id from the frontend, exchange it for user data."""
    import httpx
    body = await request.json()
    session_id = body.get("session_id")
    if not session_id:
        raise HTTPException(status_code=400, detail="session_id required")
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            r = await client.get(
                "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data",
                headers={"X-Session-ID": session_id},
            )
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"Auth provider unreachable: {e}")
    if r.status_code != 200:
        raise HTTPException(status_code=401, detail="Invalid session")
    data = r.json()
    db = get_db()
    email = data["email"].lower().strip()
    user = await db.users.find_one({"email": email})
    if not user:
        user = {
            "id": new_id(),
            "email": email,
            "name": data.get("name", email.split("@")[0]),
            "password_hash": None,
            "role": "user",
            "plan_id": "free",
            "avatar_url": data.get("picture"),
            "auth_provider": "google",
            "created_at": utcnow_iso(),
        }
        await db.users.insert_one(user)
        await db.subscriptions.insert_one({
            "id": new_id(), "user_id": user["id"], "plan_id": "free",
            "status": "active", "started_at": utcnow_iso(), "renews_at": None,
        })
    access = create_access_token(user["id"], user["email"], user.get("role", "user"))
    refresh = create_refresh_token(user["id"])
    set_auth_cookies(response, access, refresh)
    return {"user": _public_user(user), "access_token": access}

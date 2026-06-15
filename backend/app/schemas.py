"""Pydantic schemas for DeployDock v2."""
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, EmailStr, Field
import uuid


def _id() -> str:
    return str(uuid.uuid4())


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ----- Auth -----
class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    name: str = Field(min_length=1)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class ForgotPasswordIn(BaseModel):
    email: EmailStr


class ResetPasswordIn(BaseModel):
    token: str
    new_password: str = Field(min_length=6)


# ----- Project -----
class EnvVarIn(BaseModel):
    key: str
    value: str


class ProjectCreate(BaseModel):
    name: str
    framework: str
    repo_url: Optional[str] = ""
    build_command: str = "yarn build"
    output_dir: str = "build"
    install_command: str = "yarn install"
    env_vars: List[EnvVarIn] = []
    branch: str = "main"


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    framework: Optional[str] = None
    repo_url: Optional[str] = None
    build_command: Optional[str] = None
    output_dir: Optional[str] = None
    install_command: Optional[str] = None
    branch: Optional[str] = None


# ----- Domains -----
class AttachDomainIn(BaseModel):
    project_id: str
    domain: str
    set_primary: bool = False


class PurchaseDomainIn(BaseModel):
    domain: str
    years: int = 1
    auto_renew: bool = True


class DnsRecordIn(BaseModel):
    type: str  # A, AAAA, CNAME, TXT, MX
    name: str
    value: str
    ttl: int = 3600
    priority: Optional[int] = None


# ----- Billing -----
class UpgradePlanIn(BaseModel):
    plan_id: str  # free | pro | business

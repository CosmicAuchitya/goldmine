"""Isolated FastAPI Router for Multi-Tenant Authentication & Workspace Team RBAC."""
from typing import Any, Callable, Dict, Optional
from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, Field

from . import import_engine_module


class AuthRegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=8, max_length=128)
    workspace_name: Optional[str] = Field(None, max_length=80)


class AuthLoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=1, max_length=128)


class TeamInviteRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=160)
    role: str = Field("analyst", description="owner | analyst | viewer")


class TeamAcceptInviteRequest(BaseModel):
    invite_token: str = Field(..., min_length=8, max_length=256)
    password: str = Field(..., min_length=8, max_length=128)


class TeamRoleUpdateRequest(BaseModel):
    role: str = Field(..., description="owner | analyst | viewer")


def build_auth_router(
    *,
    get_auth_manager: Callable[[], Any],
    require_role: Callable,
) -> APIRouter:
    router = APIRouter()
    sanitize_tenant_id = import_engine_module("tenant_auth").sanitize_tenant_id

    @router.post("/api/v1/auth/register", status_code=status.HTTP_201_CREATED, tags=["Authentication"])
    def register_account(req: AuthRegisterRequest) -> Dict[str, Any]:
        """Creates an isolated multi-tenant workspace account and returns a signed Bearer token."""
        try:
            return get_auth_manager().register_user(req.email, req.password, req.workspace_name)
        except ValueError as ve:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))

    @router.post("/api/v1/auth/login", tags=["Authentication"])
    def login_account(req: AuthLoginRequest) -> Dict[str, Any]:
        """Authenticates a tenant user and returns a signed Bearer token."""
        res = get_auth_manager().authenticate_user(req.email, req.password)
        if not res:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
        return res

    @router.get("/api/v1/auth/me", tags=["Authentication"])
    def get_current_account(request: Request) -> Dict[str, Any]:
        """Returns the authenticated user's isolated tenant profile."""
        if getattr(request.state, "auth_user", None):
            return {"authenticated": True, "user": request.state.auth_user}
        if getattr(request.state, "is_admin", False):
            return {"authenticated": True, "role": "admin", "tenant_id": "*"}
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated.")

    @router.get("/api/v1/team/members", tags=["Team RBAC"])
    def list_team_members(request: Request, tenant_id: Optional[str] = None) -> Dict[str, Any]:
        """Lists all workspace members, roles (owner/analyst/viewer), and active pending invites."""
        auth_tenant = getattr(request.state, "auth_tenant_id", None)
        is_admin = bool(getattr(request.state, "is_admin", False))
        eff_tid = sanitize_tenant_id(auth_tenant) if (auth_tenant and not is_admin) else sanitize_tenant_id(tenant_id or auth_tenant or "default_tenant")
        return {"status": "success", **get_auth_manager().list_workspace_members(eff_tid)}

    @router.post("/api/v1/team/invite", status_code=status.HTTP_201_CREATED, tags=["Team RBAC"])
    def invite_team_member(req: TeamInviteRequest, request: Request) -> Dict[str, Any]:
        """Owner-only: creates a cryptographically hashed single-use invite token for a new Analyst, Viewer, or Co-Owner."""
        require_role(request, "owner")
        auth_tenant = getattr(request.state, "auth_tenant_id", None)
        auth_user = getattr(request.state, "auth_user", None) or {}
        eff_tid = sanitize_tenant_id(auth_tenant or "default_tenant")
        ws_name = str(auth_user.get("workspace_name") or eff_tid)
        inviter = str(auth_user.get("email") or "owner")
        try:
            return get_auth_manager().create_team_invite(
                tenant_id=eff_tid,
                workspace_name=ws_name,
                inviter_email=inviter,
                target_email=req.email,
                role=req.role,
            )
        except ValueError as ve:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))

    @router.post("/api/v1/team/accept-invite", status_code=status.HTTP_201_CREATED, tags=["Team RBAC"])
    def accept_team_invite(req: TeamAcceptInviteRequest) -> Dict[str, Any]:
        """Redeems a single-use workspace invite token, creates the member with their assigned role, and returns a Bearer token."""
        try:
            return get_auth_manager().accept_team_invite(req.invite_token, req.password)
        except ValueError as ve:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))

    @router.patch("/api/v1/team/members/{user_id}/role", tags=["Team RBAC"])
    def update_team_member_role(user_id: str, req: TeamRoleUpdateRequest, request: Request) -> Dict[str, Any]:
        """Owner-only: updates a teammate's RBAC role (owner | analyst | viewer) with instant enforcement."""
        require_role(request, "owner")
        auth_tenant = getattr(request.state, "auth_tenant_id", None)
        eff_tid = sanitize_tenant_id(auth_tenant or "default_tenant")
        try:
            return get_auth_manager().update_member_role(eff_tid, user_id, req.role)
        except KeyError as ke:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ke))
        except ValueError as ve:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))

    @router.delete("/api/v1/team/members/{user_id}", tags=["Team RBAC"])
    def remove_team_member(user_id: str, request: Request) -> Dict[str, Any]:
        """Owner-only: removes a teammate from the workspace and immediately revokes their active Bearer tokens."""
        require_role(request, "owner")
        auth_tenant = getattr(request.state, "auth_tenant_id", None)
        eff_tid = sanitize_tenant_id(auth_tenant or "default_tenant")
        try:
            return get_auth_manager().remove_member(eff_tid, user_id)
        except KeyError as ke:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ke))
        except ValueError as ve:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))

    return router

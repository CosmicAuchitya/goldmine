"""Isolated FastAPI Router for Global Subscription Billing, Stripe & Razorpay Webhooks."""
from typing import Any, Callable, Dict, Optional
from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, Field

from . import import_engine_module


class BillingCheckoutRequest(BaseModel):
    plan_id: str = Field(..., description="Target paid plan: 'starter', 'pro', or 'enterprise'")
    provider: str = Field("stripe", description="Payment gateway: 'stripe' (global USD/EUR/GBP) or 'razorpay' (India INR/UPI)")
    success_url: str = Field("https://app.dataxray.io/app?billing=success", max_length=500)
    cancel_url: str = Field("https://app.dataxray.io/app?billing=cancelled", max_length=500)


def build_billing_router(
    *,
    get_billing_manager: Callable[[], Any],
    require_role: Callable,
) -> APIRouter:
    router = APIRouter(tags=["Billing & Subscriptions"])
    sanitize_tenant_id = import_engine_module("tenant_auth").sanitize_tenant_id

    @router.get("/api/v1/billing/plans")
    def list_billing_plans() -> Dict[str, Any]:
        """Public global pricing and quota matrix (USD & INR) for Free, Starter, Pro, and Enterprise plans."""
        return {
            "status": "success",
            "plans": get_billing_manager().get_plan_catalog(),
            "providers": ["stripe", "razorpay"],
        }

    @router.get("/api/v1/billing/status")
    def get_billing_status(request: Request, tenant_id: Optional[str] = None) -> Dict[str, Any]:
        """Returns the authenticated tenant's active subscription plan, usage counts, and remaining monthly quota."""
        auth_tenant = getattr(request.state, "auth_tenant_id", None)
        is_admin = bool(getattr(request.state, "is_admin", False))
        if auth_tenant and not is_admin:
            target_tid = sanitize_tenant_id(auth_tenant)
        else:
            target_tid = sanitize_tenant_id(tenant_id or auth_tenant or "default_tenant")
        return get_billing_manager().get_tenant_billing_status(target_tid)

    @router.post("/api/v1/billing/checkout")
    def create_billing_checkout(req: BillingCheckoutRequest, request: Request) -> Dict[str, Any]:
        """Initiates a Stripe (Global) or Razorpay (India UPI/Cards) upgrade checkout session for the authenticated tenant."""
        require_role(request, "owner")
        auth_tenant = getattr(request.state, "auth_tenant_id", None)
        auth_user = getattr(request.state, "auth_user", None) or {}
        is_admin = bool(getattr(request.state, "is_admin", False))
        target_tid = sanitize_tenant_id(auth_tenant or ("default_tenant" if is_admin else "default_tenant"))
        try:
            return get_billing_manager().create_checkout_session(
                tenant_id=target_tid,
                plan_id=req.plan_id,
                provider=req.provider,
                success_url=req.success_url,
                cancel_url=req.cancel_url,
                customer_email=auth_user.get("email"),
            )
        except ValueError as ve:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Payment provider error: {exc}")

    @router.post("/api/v1/billing/webhooks/stripe")
    async def stripe_billing_webhook(request: Request) -> Dict[str, Any]:
        """Cryptographically verifies Stripe-Signature (HMAC-SHA256 + 300s replay guard) and updates tenant plan idempotently."""
        raw_body = await request.body()
        if len(raw_body) > 1_048_576:
            raise HTTPException(status_code=413, detail="Webhook payload exceeds 1 MB limit.")
        sig_header = request.headers.get("Stripe-Signature", "")
        try:
            return get_billing_manager().handle_stripe_webhook(raw_body, sig_header)
        except PermissionError as pe:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(pe))
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Malformed Stripe webhook: {exc}")

    @router.post("/api/v1/billing/webhooks/razorpay")
    async def razorpay_billing_webhook(request: Request) -> Dict[str, Any]:
        """Cryptographically verifies X-Razorpay-Signature (HMAC-SHA256) and updates tenant plan idempotently."""
        raw_body = await request.body()
        if len(raw_body) > 1_048_576:
            raise HTTPException(status_code=413, detail="Webhook payload exceeds 1 MB limit.")
        sig_header = request.headers.get("X-Razorpay-Signature", "")
        try:
            return get_billing_manager().handle_razorpay_webhook(raw_body, sig_header)
        except PermissionError as pe:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(pe))
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Malformed Razorpay webhook: {exc}")

    return router

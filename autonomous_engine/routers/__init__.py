"""Modular FastAPI APIRouter package for DataX-Ray Enterprise Server."""
import importlib


def import_engine_module(mod_name: str):
    """Imports a parent autonomous_engine module in both package and direct-script runs."""
    pkg = __package__ or ""
    parent_pkg = pkg.rsplit(".", 1)[0] if "." in pkg else ""
    if parent_pkg:
        try:
            return importlib.import_module(f".{mod_name}", package=parent_pkg)
        except ImportError:
            pass
    return importlib.import_module(mod_name)


from .predict_router import build_predict_router
from .i18n_router import build_i18n_router
from .boardroom_router import build_boardroom_router
from .system_router import build_system_router
from .auth_router import build_auth_router
from .billing_router import build_billing_router
from .jobs_router import build_jobs_router
from .connectors_router import build_connectors_router
from .reports_router import build_reports_router
from .usage_admin_router import build_usage_admin_router


__all__ = [
    "build_predict_router",
    "build_i18n_router",
    "build_boardroom_router",
    "build_system_router",
    "build_auth_router",
    "build_billing_router",
    "build_jobs_router",
    "build_connectors_router",
    "build_reports_router",
    "build_usage_admin_router",
    "import_engine_module",
]

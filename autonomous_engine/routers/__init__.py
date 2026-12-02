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


__all__ = [
    "build_predict_router",
    "build_i18n_router",
    "build_boardroom_router",
    "build_system_router",
    "import_engine_module",
]

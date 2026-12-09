"""
================================================================================
ENTERPRISE COMMON UTILITIES, AST SECURITY GATE & SANITIZATION HELPERS
================================================================================
Houses shared text-processing, AST security auditing, subprocess environment
scrubbing, SQL identifier quoting, and workspace path-traversal guards used
across multiple pipeline stages.
================================================================================
"""

import ast
import os
import re
import shutil
import zipfile
from pathlib import Path
from typing import Dict, List, Optional, Set, Union


FORBIDDEN_ETL_IMPORTS: Set[str] = {
    "subprocess", "socket", "ssl", "http", "urllib", "urllib3", "requests",
    "httpx", "aiohttp", "websocket", "websockets", "ftplib", "smtplib",
    "poplib", "imaplib", "telnetlib", "xmlrpc", "ctypes", "cffi", "winreg",
    "msvcrt", "pty", "tty", "termios", "webbrowser", "pickle", "_pickle",
    "cPickle", "marshal", "shelve", "dill", "cloudpickle", "importlib",
    "builtins", "code", "codeop", "runpy", "dotenv", "paramiko", "fabric",
    "shutil", "posix", "nt",
}

FORBIDDEN_BUILTIN_CALLS: Set[str] = {
    "eval", "exec", "compile", "__import__", "breakpoint", "input",
    "getattr", "setattr", "delattr", "globals", "locals", "vars",
}

FORBIDDEN_OS_METHODS: Set[str] = {
    "system", "popen", "remove", "unlink", "rmdir", "removedirs", "kill",
    "putenv", "unsetenv", "chmod", "chown", "chroot", "fork", "forkpty",
    "spawnl", "spawnle", "spawnlp", "spawnlpe", "spawnv", "spawnve",
    "spawnvp", "spawnvpe", "execl", "execle", "execlp", "execlpe",
    "execv", "execve", "execvp", "execvpe", "startfile",
}

FORBIDDEN_UNCONDITIONAL_OS_ATTRS: Set[str] = {
    "system", "popen", "startfile", "fork", "forkpty", "chroot",
    "spawnl", "spawnle", "spawnlp", "spawnlpe", "spawnv", "spawnve",
    "spawnvp", "spawnvpe", "execl", "execle", "execlp", "execlpe",
    "execv", "execve", "execvp", "execvpe",
}

FORBIDDEN_PANDAS_METHODS: Set[str] = {
    "read_pickle", "to_pickle",
}

FORBIDDEN_DESTRUCTIVE_METHODS: Set[str] = {
    "rmtree", "unlink", "rmdir", "move", "copyfile", "copy2", "copytree",
}

FORBIDDEN_DUNDER_ATTRS: Set[str] = {
    "__subclasses__", "__globals__", "__builtins__", "__code__", "__closure__",
}

SENSITIVE_ENV_SUBSTRINGS = (
    "API_KEY", "SECRET", "TOKEN", "PASSWORD", "PASSWD", "CREDENTIAL",
    "PRIVATE_KEY", "ACCESS_KEY", "AUTH", "KAGGLE_KEY", "GEMINI",
    "OPENROUTER", "OPENAI", "ANTHROPIC", "AWS_SECRET", "AZURE_CLIENT",
)


def extract_python_code_robust(raw_text: str) -> str:
    """
    Extracts raw Python code safely even if model includes conversational preamble
    or markdown code fences (```python ... ```).
    """
    text = str(raw_text or "").strip()
    match = re.search(r'```(?:python)?\s*([\s\S]*?)\s*```', text, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return text


def validate_etl_ast_security(code: str) -> List[str]:
    """
    Static AST Security Gate executed BEFORE running any LLM-generated ETL code.
    Blocks network access, subprocess spawning, dynamic eval/exec, destructive
    filesystem deletions, aliased OS/pickle bypasses, and .env credential reads.
    Returns a list of violation descriptions (empty list == safe to execute).
    """
    violations: List[str] = []
    try:
        tree = ast.parse(code)
    except SyntaxError as se:
        return [f"SyntaxError during AST security scan: {se}"]

    # Pass 1: Track module aliases and direct symbol imports to defeat alias bypasses
    # (e.g. `import os as o; o.system(...)`, `from os import system`, `import pandas as p; p.read_pickle(...)`)
    os_aliases: Set[str] = {"os"}
    pandas_aliases: Set[str] = {"pd", "pandas"}
    direct_forbidden_symbols: Dict[str, str] = {}

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_mod = alias.name.split(".")[0]
                bound_name = alias.asname or root_mod
                if root_mod in FORBIDDEN_ETL_IMPORTS:
                    violations.append(
                        f"Line {node.lineno}: Forbidden module import '{alias.name}' blocked by AST Security Gate."
                    )
                elif root_mod == "os":
                    os_aliases.add(bound_name)
                elif root_mod == "pandas":
                    pandas_aliases.add(bound_name)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                root_mod = node.module.split(".")[0]
                if root_mod in FORBIDDEN_ETL_IMPORTS:
                    violations.append(
                        f"Line {node.lineno}: Forbidden from-import '{node.module}' blocked by AST Security Gate."
                    )
                elif root_mod == "os":
                    for alias in node.names:
                        if alias.name == "*":
                            violations.append(
                                f"Line {node.lineno}: Wildcard 'from os import *' blocked by AST Security Gate."
                            )
                        elif alias.name in FORBIDDEN_OS_METHODS:
                            bound_name = alias.asname or alias.name
                            direct_forbidden_symbols[bound_name] = f"os.{alias.name}"
                            violations.append(
                                f"Line {node.lineno}: Forbidden OS symbol import 'from os import {alias.name}' blocked by AST Security Gate."
                            )
                elif root_mod == "pandas":
                    for alias in node.names:
                        if alias.name in FORBIDDEN_PANDAS_METHODS:
                            bound_name = alias.asname or alias.name
                            direct_forbidden_symbols[bound_name] = f"pandas.{alias.name}"
                            violations.append(
                                f"Line {node.lineno}: Forbidden unsafe deserialization import 'from pandas import {alias.name}' blocked by AST Security Gate."
                            )

    # Pass 2: Audit calls, attributes, runtime symbols, and .env paths
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name):
                if func.id in FORBIDDEN_BUILTIN_CALLS:
                    violations.append(
                        f"Line {node.lineno}: Forbidden builtin call '{func.id}()' blocked by AST Security Gate."
                    )
                elif func.id in direct_forbidden_symbols:
                    violations.append(
                        f"Line {node.lineno}: Forbidden imported call '{func.id}()' ({direct_forbidden_symbols[func.id]}) blocked by AST Security Gate."
                    )
            elif isinstance(func, ast.Attribute):
                attr = func.attr
                if attr in FORBIDDEN_DESTRUCTIVE_METHODS:
                    violations.append(
                        f"Line {node.lineno}: Destructive filesystem call '.{attr}()' blocked by AST Security Gate."
                    )
                elif attr in FORBIDDEN_PANDAS_METHODS:
                    violations.append(
                        f"Line {node.lineno}: Unsafe pickle call '.{attr}()' blocked by AST Security Gate."
                    )
                elif attr in FORBIDDEN_UNCONDITIONAL_OS_ATTRS:
                    violations.append(
                        f"Line {node.lineno}: Forbidden OS execution call '.{attr}()' blocked by AST Security Gate."
                    )
                elif isinstance(func.value, ast.Name) and func.value.id in os_aliases and attr in FORBIDDEN_OS_METHODS:
                    violations.append(
                        f"Line {node.lineno}: Forbidden OS call '{func.value.id}.{attr}()' blocked by AST Security Gate."
                    )
                elif isinstance(func.value, ast.Name) and func.value.id in pandas_aliases and attr in FORBIDDEN_PANDAS_METHODS:
                    violations.append(
                        f"Line {node.lineno}: Unsafe deserialization '{func.value.id}.{attr}()' blocked by AST Security Gate."
                    )

        # 3. Block dunder sandbox-escape attributes & __builtins__ introspection
        elif isinstance(node, ast.Attribute) and node.attr in FORBIDDEN_DUNDER_ATTRS:
            violations.append(
                f"Line {node.lineno}: Sandbox-escape attribute '{node.attr}' blocked by AST Security Gate."
            )
        elif isinstance(node, ast.Name) and node.id in {"__builtins__", "__loader__", "__spec__"}:
            violations.append(
                f"Line {node.lineno}: Restricted runtime symbol '{node.id}' blocked by AST Security Gate."
            )

        # 4. Block direct .env secret file access inside ETL scripts
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            val_low = node.value.strip().lower()
            if val_low == ".env" or val_low.endswith(("/.env", "\\.env")):
                violations.append(
                    f"Line {node.lineno}: Direct access to '.env' credential file is forbidden inside ETL scripts."
                )

    return violations


def build_sanitized_subprocess_env(extra_env: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """
    Constructs a least-privilege environment dictionary for child ETL subprocesses,
    stripping all API keys, cloud tokens, and credentials from os.environ.
    """
    clean_env: Dict[str, str] = {}
    for k, v in os.environ.items():
        k_up = k.upper()
        if any(secret_tok in k_up for secret_tok in SENSITIVE_ENV_SUBSTRINGS):
            continue
        clean_env[k] = v

    clean_env["PYTHONIOENCODING"] = "utf-8"
    clean_env["PYTHONUTF8"] = "1"
    if extra_env:
        clean_env.update(extra_env)
    return clean_env


def sanitize_untrusted_metadata_token(val: str, max_len: int = 120) -> str:
    """
    Neutralizes control characters, newlines, markdown code-fence breakouts,
    and prompt-delimiter injections inside untrusted table/column/sheet names.
    """
    s = str(val or "")
    # Remove ASCII control characters and normalize whitespace to single space
    s = re.sub(r'[\x00-\x1f\x7f]+', ' ', s)
    # Remove prompt-boundary / code-fence breakout sequences
    s = s.replace("```", "").replace("<|", "").replace("|>", "")
    s = re.sub(r'\s+', ' ', s).strip()
    if len(s) > max_len:
        s = s[:max_len].rstrip()
    return s


def quote_sql_ident(ident: str) -> str:
    """
    Safely quotes a SQL column/table identifier by doubling internal double quotes,
    preventing SQL identifier injection and reserved-keyword syntax errors.
    """
    clean = str(ident or "").replace("\x00", "")
    escaped = clean.replace('"', '""')
    return f'"{escaped}"'


def resolve_safe_workspace_path(user_path: str, workspace_root: Optional[Path] = None) -> Path:
    """
    Resolves a user-supplied path and verifies it stays strictly within workspace_root,
    enforcing cross-platform (POSIX + Windows) path-traversal, drive-path, and UNC guards
    before canonical resolution.
    """
    root = (workspace_root or Path.cwd()).resolve()
    raw = str(user_path or "").strip()
    if not raw:
        raise ValueError("Security Violation: Empty workspace path rejected.")
    if "\x00" in raw:
        raise ValueError(f"Security Violation: Null byte in path '{user_path}' rejected.")

    # Reject UNC network paths (\\server\share, //server/share) and leading backslash roots on all OSes
    if raw.startswith("\\\\") or raw.startswith("//") or raw.startswith("\\"):
        raise ValueError(
            f"Security Violation: UNC or root-anchored backslash path '{user_path}' rejected."
        )

    # Reject Windows drive-letter paths on POSIX and drive-relative forms (e.g. C:foo) everywhere
    if re.match(r"^[A-Za-z]:", raw):
        if os.name != "nt" or len(raw) < 3 or raw[2] not in ("/", "\\"):
            raise ValueError(
                f"Security Violation: Windows drive path '{user_path}' rejected."
            )

    # Enforce traversal check across BOTH POSIX ('/') and Windows ('\') path separators
    segments = [seg for seg in re.split(r"[/\\]+", raw) if seg]
    if any(seg == ".." for seg in segments):
        raise ValueError(
            f"Security Violation: Directory traversal segment ('..') in path '{user_path}' rejected."
        )
    # Reject embedded Windows drive / NTFS alternate data stream colons outside leading drive prefix
    start_idx = 1 if (os.name == "nt" and re.match(r"^[A-Za-z]:$", segments[0] if segments else "")) else 0
    if any(":" in seg for seg in segments[start_idx:]):
        raise ValueError(
            f"Security Violation: Disallowed colon/drive specifier in path '{user_path}' rejected."
        )

    normalized_raw = raw.replace("\\", "/") if os.name != "nt" else raw
    raw_p = Path(normalized_raw)
    resolved = raw_p.resolve() if raw_p.is_absolute() else (root / raw_p).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(
            f"Security Violation: Path '{user_path}' resolves outside workspace root '{root}'."
        )
    return resolved


FACT_PARQUET_FILENAME = "bi_ready_fact.parquet"
ENRICHED_FACT_PARQUET_FILENAME = "bi_enriched_fact.parquet"
LEGACY_FACT_PARQUET_ALIASES = ("fact_bi_ready.parquet",)


def locate_primary_fact_parquet(
    out_dir: Union[str, Path],
    allow_legacy: bool = True,
) -> Optional[Path]:
    """
    Canonical primary fact Parquet resolver used across all DataX-Ray stages.
    Resolution precedence:
      1. Canonical `bi_ready_fact.parquet`
      2. Optional legacy aliases (`fact_bi_ready.parquet`) when `allow_legacy=True`
      3. Non-enriched `*fact*.parquet`, then `bi_ready_*.parquet`, then first non-enriched `*.parquet`
    Strictly never returns `bi_enriched_fact.parquet` (or any `*enriched*.parquet`).
    """
    out = Path(out_dir)
    if not out.exists():
        return None

    primary = out / FACT_PARQUET_FILENAME
    if primary.exists() and primary.is_file():
        return primary

    if allow_legacy:
        for alias in LEGACY_FACT_PARQUET_ALIASES:
            legacy = out / alias
            if legacy.exists() and legacy.is_file():
                return legacy

    legacy_exclude = set() if allow_legacy else set(LEGACY_FACT_PARQUET_ALIASES)
    non_enriched = [
        p for p in sorted(out.glob("*.parquet"))
        if p.is_file()
        and "enriched" not in p.name.lower()
        and p.name not in legacy_exclude
    ]
    for p in non_enriched:
        if "fact" in p.name.lower():
            return p
    for p in non_enriched:
        if p.name.lower().startswith("bi_ready_"):
            return p
    if non_enriched:
        return non_enriched[0]
    return None


MAX_UNCOMPRESSED_BYTES = 2 * 1024 * 1024 * 1024  # 2 GB ZIP safety ceiling


def safe_extract_zip(
    zip_path: Path,
    dest_dir: Path,
    max_bytes: int = MAX_UNCOMPRESSED_BYTES,
    flatten_tabular: bool = False,
) -> None:
    """
    Extracts a ZIP archive safely into dest_dir while blocking:
    1. Zip-Slip path traversal ('../', absolute paths, drive letters)
    2. Symbolic link archive entries
    3. Decompression bombs exceeding max_bytes
    """
    dest_root = dest_dir.resolve()
    dest_root.mkdir(parents=True, exist_ok=True)
    total_uncompressed = 0

    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            is_symlink = ((member.external_attr >> 16) & 0o170000) == 0o120000
            if is_symlink:
                raise ValueError(f"Security Violation: Refusing symlink entry '{member.filename}' in archive.")

            target_path = (dest_root / member.filename).resolve()
            if not target_path.is_relative_to(dest_root):
                raise ValueError(
                    f"Security Violation (Zip-Slip Blocked): Archive entry '{member.filename}' escapes '{dest_root}'."
                )

            total_uncompressed += max(member.file_size, 0)
            if total_uncompressed > max_bytes:
                raise ValueError(
                    f"Security Violation (Zip-Bomb Blocked): Uncompressed archive size exceeds {max_bytes:,} bytes."
                )

        tabular_exts = {".csv", ".tsv", ".txt", ".xlsx", ".xls", ".parquet"}
        for member in zf.infolist():
            norm_parts = [p for p in Path(member.filename).parts if p not in ("", ".")]
            if not norm_parts:
                continue
            fname = norm_parts[-1]
            if any(p == "__MACOSX" for p in norm_parts) or fname.startswith("._") or fname in (".DS_Store", "Thumbs.db", "desktop.ini"):
                continue

            if member.is_dir():
                target_path = (dest_root / member.filename).resolve()
                target_path.mkdir(parents=True, exist_ok=True)
                continue

            ext_low = Path(fname).suffix.lower()
            if flatten_tabular and len(norm_parts) > 1 and ext_low in tabular_exts:
                flat_target = (dest_root / fname).resolve()
                if flat_target.exists():
                    parent_tag = "_".join(norm_parts[:-1]).replace(" ", "_")
                    flat_target = (dest_root / f"{parent_tag}__{fname}").resolve()
                if not flat_target.is_relative_to(dest_root):
                    raise ValueError(f"Security Violation (Zip-Slip Blocked): Archive entry '{member.filename}' escapes '{dest_root}'.")
                with zf.open(member, "r") as src, open(flat_target, "wb") as dst:
                    shutil.copyfileobj(src, dst)
            else:
                target_path = (dest_root / member.filename).resolve()
                target_path.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(member, "r") as src, open(target_path, "wb") as dst:
                    shutil.copyfileobj(src, dst)

import json
import os
import re
import subprocess
import sys

MAX_COMMIT_FILE_BYTES = 5 * 1024 * 1024  # 5 MB
SAFE_ENV_NAMES = {".env.example", ".env.sample", ".env.template"}
SECRET_EXTENSIONS = (".pem", ".key", ".p12", ".pfx")
SECRET_BASENAMES = {"id_rsa", "id_ed25519", "id_dsa", ".npmrc", ".pypirc"}
SECRET_NAME_RE = re.compile(
    r"(?:credentials|secrets?)(?:[._-].*)?\.(?:json|ya?ml|toml|ini|txt)$"
)
BLOCKED_DATA_EXTENSIONS = {
    ".csv", ".tsv", ".parquet", ".feather", ".xlsx", ".xls",
    ".pkl", ".pickle", ".joblib", ".h5", ".hdf5", ".db", ".sqlite", ".sqlite3",
}

SHELL_READ_RE = re.compile(
    r"\b(?:cat|type|gc|get-content|more|less|head|tail|findstr|select-string|grep)\b|open\s*\(",
    re.IGNORECASE,
)
SHELL_SECRET_TOKEN_RE = re.compile(
    r"(?<![\w.-])(?:\.env(?:\.(?!example\b|sample\b|template\b)[\w-]+)?|"
    r"[\w.-]+\.(?:pem|key|p12|pfx)|(?:credentials|secrets?)[\w.-]*\.(?:json|ya?ml|toml))(?![\w.-])",
    re.IGNORECASE,
)
RAW_DATA_CMD_RE = re.compile(r"(?:^|[\s'\"`/])data/raw(?:/|$|[\s'\"`])", re.IGNORECASE)
SHELL_WRITE_DELETE_RE = re.compile(
    r"\b(?:remove-item|rm|del|ri|erase|move-item|mv|set-content|add-content|"
    r"out-file|truncate|unlink|to_csv|to_parquet|to_excel)\b|>>|(?<!-)>(?!>)",
    re.IGNORECASE,
)
GIT_COMMIT_RE = re.compile(r"\bgit\s+(?:-[^\s]+\s+)*commit\b", re.IGNORECASE)
GIT_COMMIT_ALL_RE = re.compile(
    r"\bgit\s+(?:-[^\s]+\s+)*commit\b.*(?:\s--all\b|\s-[a-z]*a[a-z]*\b)",
    re.IGNORECASE,
)
GIT_DESTRUCTIVE_RE = re.compile(
    r"\bgit\s+(?:-[^\s]+\s+)*(?:"
    r"push\b.*(?:\s--force(?:-with-lease)?\b|\s-f\b|\s(?:main|master)\b)|"
    r"reset\s+--hard\b|"
    r"clean\s+-[a-z]*f|"
    r"clean\s+--force\b|"
    r"checkout\s+--\s+\.(?:\s|$)|"
    r"restore\s+(?:--worktree\s+)?\.(?:\s|$)"
    r")",
    re.IGNORECASE,
)
RECURSIVE_DELETE_RE = re.compile(
    r"(?:\bremove-item\b.*\s-recurse\b|\brm\s+-[a-z]*r|\b(?:rmdir|rd)\s+/s\b)",
    re.IGNORECASE,
)
SAFE_CACHE_ONLY_RE = re.compile(
    r"(?:^|[\s'\"`/\\])(?:__pycache__|\.pytest_cache|\.ruff_cache|\.mypy_cache)(?:$|[\s'\"`/\\])",
    re.IGNORECASE,
)

# SQL DDL/DML guards (skip plain git / text-search / read-only file viewers)
NON_SQL_EXEC_PREFIX_RE = re.compile(
    r"^\s*(?:git|grep|rg|findstr|select-string|cat|type|gc|get-content|head|tail|more|less)\b",
    re.IGNORECASE,
)
SQL_FILE_REF_RE = re.compile(
    r"(?:(?:^|\s)(?:-f|--file|-i)\s+|<\s*)['\"]?([^'\"\s;]+\.sql)['\"]?",
    re.IGNORECASE,
)
SQL_BLOCK_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
SQL_LINE_COMMENT_RE = re.compile(r"--[^\r\n]*")
SQL_DENY_PATTERNS = [
    (re.compile(r"\bdrop\s+(?:database|schema)\b", re.IGNORECASE), "DROP DATABASE/SCHEMA"),
    (re.compile(r"\btruncate\s+(?:table\s+)?[\w.\"`\[\]]+", re.IGNORECASE), "TRUNCATE"),
]
SQL_DELETE_RE = re.compile(r"\bdelete\s+from\s+[\w.\"`\[\]]+", re.IGNORECASE)
SQL_UPDATE_RE = re.compile(r"\bupdate\s+[\w.\"`\[\]]+\s+set\b", re.IGNORECASE)
SQL_WHERE_RE = re.compile(r"\bwhere\b", re.IGNORECASE)
SQL_ASK_PATTERNS = [
    (re.compile(r"\bdrop\s+(?:table|view|materialized\s+view|index)\b", re.IGNORECASE), "DROP TABLE/VIEW/INDEX"),
    (re.compile(r"\balter\s+table\b[\s\S]*\bdrop\b", re.IGNORECASE), "ALTER TABLE ... DROP"),
]


def is_secret_basename(basename: str) -> bool:
    b = basename.lower()
    if (b == ".env" or b.startswith(".env.")) and b not in SAFE_ENV_NAMES:
        return True
    if b.endswith(SECRET_EXTENSIONS) or b in SECRET_BASENAMES:
        return True
    return bool(SECRET_NAME_RE.match(b))


def emit(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False))


def _git_lines(cwd: str, args: list[str]) -> list[str]:
    try:
        res = subprocess.run(
            ["git", "-C", cwd, *args],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        if res.returncode != 0:
            return []
        return [line.strip() for line in res.stdout.splitlines() if line.strip()]
    except Exception:
        return []


def _notebook_has_outputs(path: str) -> bool:
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as fh:
            nb = json.load(fh)
        for cell in nb.get("cells", []):
            if cell.get("cell_type") == "code" and cell.get("outputs"):
                return True
    except Exception:
        return False
    return False


def check_git_commit_files(cwd: str, include_all_modified: bool) -> tuple[list[str], list[str]]:
    """Returns (deny_issues, ask_notebooks_with_outputs)."""
    files = set(_git_lines(cwd, ["diff", "--cached", "--name-only"]))
    if include_all_modified:
        files.update(_git_lines(cwd, ["diff", "--name-only"]))

    deny_issues = []
    dirty_notebooks = []
    for rel in sorted(files):
        norm = rel.replace("\\", "/")
        base = os.path.basename(norm)
        _, ext = os.path.splitext(base.lower())

        if is_secret_basename(base):
            deny_issues.append(f"{rel} (secret/credential file)")
            continue
        if ext in BLOCKED_DATA_EXTENSIONS:
            deny_issues.append(f"{rel} (blocked data/model extension '{ext}')")
            continue

        full = os.path.join(cwd, rel)
        try:
            if os.path.isfile(full):
                size = os.path.getsize(full)
                if size > MAX_COMMIT_FILE_BYTES:
                    mb = size / (1024 * 1024)
                    deny_issues.append(f"{rel} ({mb:.1f} MB > 5 MB limit)")
                    continue
                if ext == ".ipynb" and _notebook_has_outputs(full):
                    dirty_notebooks.append(rel)
        except OSError:
            pass
    return deny_issues, dirty_notebooks


def check_sql_payload(cmd_norm: str, cwd: str) -> tuple[str, str] | None:
    """Inspects inline SQL and referenced .sql files (-f / --file / -i / <) for destructive DDL/DML."""
    if NON_SQL_EXEC_PREFIX_RE.match(cmd_norm):
        return None

    sources: list[tuple[str, str]] = [("command", cmd_norm)]
    for match in SQL_FILE_REF_RE.finditer(cmd_norm):
        rel = match.group(1)
        full = rel if os.path.isabs(rel) else os.path.join(cwd, rel)
        try:
            if os.path.isfile(full) and os.path.getsize(full) <= 1024 * 1024:
                with open(full, "r", encoding="utf-8", errors="ignore") as fh:
                    sources.append((rel, fh.read()))
        except OSError:
            pass

    ask_hit: tuple[str, str] | None = None
    for src_label, raw_text in sources:
        cleaned = SQL_LINE_COMMENT_RE.sub(" ", SQL_BLOCK_COMMENT_RE.sub(" ", raw_text))
        for stmt in cleaned.split(";"):
            s = stmt.strip()
            if not s:
                continue
            for pat, label in SQL_DENY_PATTERNS:
                if pat.search(s):
                    return ("deny", f"Blocked destructive SQL ({label}) in {src_label}.")
            if SQL_DELETE_RE.search(s) and not SQL_WHERE_RE.search(s):
                return ("deny", f"Blocked unbounded SQL DELETE FROM without WHERE in {src_label}.")
            if SQL_UPDATE_RE.search(s) and not SQL_WHERE_RE.search(s):
                return ("deny", f"Blocked unbounded SQL UPDATE ... SET without WHERE in {src_label}.")

            if ask_hit is None:
                for pat, label in SQL_ASK_PATTERNS:
                    if pat.search(s):
                        ask_hit = ("force_ask", f"Destructive SQL ({label}) in {src_label} requires explicit user confirmation.")
                        break
                if ask_hit is None and (SQL_DELETE_RE.search(s) or SQL_UPDATE_RE.search(s)):
                    ask_hit = ("force_ask", f"SQL DML mutation (DELETE/UPDATE with WHERE) in {src_label} requires explicit user confirmation.")
    return ask_hit


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        emit({"decision": "allow"})
        return 0

    tool_call = payload.get("toolCall") or {}
    args = tool_call.get("args") or {}
    cmd = str(args.get("CommandLine") or args.get("commandLine") or args.get("command") or "")
    cwd = str(payload.get("cwd") or os.getcwd())

    if not cmd:
        emit({"decision": "allow"})
        return 0

    cmd_norm = cmd.replace("\\", "/")

    # 1. Hard DENY: reading/printing .env or secret files via shell
    if SHELL_READ_RE.search(cmd_norm) and SHELL_SECRET_TOKEN_RE.search(cmd_norm):
        emit({
            "decision": "deny",
            "reason": "Blocked shell command attempting to read/print secret or .env file.",
        })
        return 0

    # 2. Hard DENY: modifying or deleting files inside data/raw/ via shell
    if RAW_DATA_CMD_RE.search(cmd_norm) and SHELL_WRITE_DELETE_RE.search(cmd_norm):
        emit({
            "decision": "deny",
            "reason": "Blocked shell command modifying or deleting files inside read-only 'data/raw/'.",
        })
        return 0

    # 3. Git commit guard: DENY data/secrets/>5MB; FORCE_ASK on .ipynb with saved cell outputs
    if GIT_COMMIT_RE.search(cmd_norm) and "--help" not in cmd_norm.lower():
        include_all = bool(GIT_COMMIT_ALL_RE.search(cmd_norm))
        deny_issues, dirty_notebooks = check_git_commit_files(cwd, include_all_modified=include_all)
        if deny_issues:
            emit({
                "decision": "deny",
                "reason": (
                    "Blocked git commit containing protected/large files: "
                    + ", ".join(deny_issues[:5])
                    + ". Unstage them and add patterns to .gitignore."
                ),
            })
            return 0
        if dirty_notebooks:
            emit({
                "decision": "force_ask",
                "reason": (
                    "Notebooks with non-empty cell outputs staged for commit (possible PII/bloat): "
                    + ", ".join(dirty_notebooks[:5])
                    + ". Clear outputs or confirm commit."
                ),
            })
            return 0

    # 4. FORCE_ASK: destructive git commands
    if GIT_DESTRUCTIVE_RE.search(cmd_norm):
        emit({
            "decision": "force_ask",
            "reason": "Destructive or protected-branch git operation requires explicit user confirmation.",
        })
        return 0

    # 5. FORCE_ASK: recursive deletion outside safe cache folders
    if RECURSIVE_DELETE_RE.search(cmd_norm):
        is_single_safe_cache = (
            SAFE_CACHE_ONLY_RE.search(cmd_norm)
            and not re.search(r"[;|&]", cmd_norm)
        )
        if not is_single_safe_cache:
            emit({
                "decision": "force_ask",
                "reason": "Recursive delete command requires explicit user confirmation.",
            })
            return 0

    # 6. SQL DDL/DML guard
    sql_verdict = check_sql_payload(cmd_norm, cwd)
    if sql_verdict is not None:
        decision, reason = sql_verdict
        emit({"decision": decision, "reason": reason})
        return 0

    emit({"decision": "allow"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

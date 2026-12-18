import json
import os
import re
import sys

SAFE_ENV_NAMES = {".env.example", ".env.sample", ".env.template"}
SECRET_EXTENSIONS = (".pem", ".key", ".p12", ".pfx")
SECRET_BASENAMES = {"id_rsa", "id_ed25519", "id_dsa", ".npmrc", ".pypirc"}
SECRET_NAME_RE = re.compile(
    r"(?:credentials|secrets?)(?:[._-].*)?\.(?:json|ya?ml|toml|ini|txt)$"
)
RAW_DATA_RE = re.compile(r"(?:^|/)data/raw(?:/|$)")


def is_secret_file(basename: str) -> bool:
    if (basename == ".env" or basename.startswith(".env.")) and basename not in SAFE_ENV_NAMES:
        return True
    if basename.endswith(SECRET_EXTENSIONS) or basename in SECRET_BASENAMES:
        return True
    return bool(SECRET_NAME_RE.match(basename))


def emit(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False))


WRITE_TOOLS = {
    "write_file", "write_to_file", "edit_file",
    "replace_file_content", "multi_replace_file_content",
}
PATH_ARG_KEYS = ("Path", "path", "AbsolutePath", "absolutePath", "TargetFile", "targetFile", "FilePath", "filePath")


def extract_path(args: dict) -> str:
    for key in PATH_ARG_KEYS:
        val = args.get(key)
        if val:
            return str(val)
    return ""


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        emit({"decision": "allow"})
        return 0

    tool_call = payload.get("toolCall") or {}
    tool_name = str(tool_call.get("name") or "")
    args = tool_call.get("args") or {}
    raw_path = extract_path(args)

    if not raw_path:
        emit({"decision": "allow"})
        return 0

    norm = raw_path.replace("\\", "/").lower()
    base = os.path.basename(norm)

    if is_secret_file(base):
        emit({
            "decision": "deny",
            "reason": (
                f"Blocked {tool_name} on secret/credential file '{base}'. "
                "Inspect variable names in code or '.env.example' instead."
            ),
        })
        return 0

    if tool_name in WRITE_TOOLS and RAW_DATA_RE.search(norm):
        emit({
            "decision": "deny",
            "reason": (
                f"Blocked {tool_name} inside read-only 'data/raw/' ('{raw_path}'). "
                "Write cleaned or derived outputs to 'data/processed/' instead."
            ),
        })
        return 0

    emit({"decision": "allow"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

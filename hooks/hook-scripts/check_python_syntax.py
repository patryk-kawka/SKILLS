import ast
import json
import os
import sys


def emit(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False))


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        emit({})
        return 0

    # Do not mask an existing tool failure
    if payload.get("error"):
        emit({})
        return 0

    tool_call = payload.get("toolCall") or {}
    args = tool_call.get("args") or {}
    raw_path = ""
    for key in ("Path", "path", "AbsolutePath", "absolutePath", "TargetFile", "targetFile", "FilePath", "filePath"):
        if args.get(key):
            raw_path = str(args[key])
            break

    if not raw_path or not raw_path.lower().endswith(".py") or not os.path.isfile(raw_path):
        emit({})
        return 0

    try:
        with open(raw_path, "r", encoding="utf-8") as fh:
            source = fh.read()
        ast.parse(source, filename=raw_path)
    except SyntaxError as exc:
        emit({
            "overwriteResult": (
                f"File saved, BUT Python SyntaxError detected in {os.path.basename(raw_path)} "
                f"at line {exc.lineno}, col {exc.offset}: {exc.msg}. "
                "Fix this syntax error before continuing."
            )
        })
        return 0
    except Exception:
        emit({})
        return 0

    emit({})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

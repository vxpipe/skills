"""Read explicit prompt parts from stdin and write the two portable agent fields."""
import json
import re
import sys
import unicodedata


def identifier(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,128}", value)


def check_tool(ref, target):
    kind = target["type"]
    if kind == "participant_transfer":
        return ref == "transfer" and set(target) == {"type"}
    if kind == "mcp":
        return (set(target) == {"type", "integration", "tool"}
                and identifier(target["integration"]) and identifier(target["tool"]))
    if set(target) != {"type", "tool"} or not identifier(target["tool"]):
        return False
    if kind == "call_variable":
        return ref == target["tool"] and ref in ("read_variables", "update_variable", "update_variables")
    return kind in ("platform", "host")


def check(part):
    text = part["text"]
    if not isinstance(text, str) or not text:
        return False
    keys = set(part) - {"kind", "text", "start", "end"}
    if part["kind"] == "participant":
        ref = part["participant_ref"]
        if not identifier(ref):
            return False
        if keys == {"participant_ref", "syntax"}:
            return part["syntax"] == "qualified" and text == "@participant:" + ref
        label = text[1:]
        return (keys == {"participant_ref"} and text.startswith("@")
                and 1 <= len(label.encode()) <= 128 and label == label.strip().strip("\ufeff")
                and unicodedata.normalize("NFC", label) == label
                and all(unicodedata.category(c) not in ("Cc", "Zl", "Zp") for c in label))
    if part["kind"] == "variable":
        field = part["field"]
        if keys != {"field", "section"} or not identifier(part["section"]):
            return False
        if not isinstance(field, str) or not field or any(unicodedata.category(char) == "Cc" for char in field):
            return False
        suffix = ("." + field if identifier(field)
                  else "[" + json.dumps(field, ensure_ascii=False) + "]")
        return text == "{{" + part["section"] + suffix + "}}"
    if part["kind"] == "tool":
        ref = part["tool_ref"]
        return (keys == {"tool_ref", "target"} and identifier(ref)
                and text == "@tool:" + ref and check_tool(ref, part["target"]))
    return False


def bind(parts):
    if not isinstance(parts, list):
        raise ValueError
    chunks, mentions = [], []
    offset = 0
    for part in parts:
        if isinstance(part, str):
            text = part
        elif isinstance(part, dict) and check(part):
            text = part["text"]
            mentions.append(dict(part, start=offset, end=offset + len(text.encode())))
        else:
            raise ValueError
        chunks.append(text)
        offset += len(text.encode())
    if offset > 32768 or not "".join(chunks).strip():
        raise ValueError
    return {"prompt": "".join(chunks), "prompt_mentions": mentions}


if __name__ == "__main__":
    try:
        print(json.dumps(bind(json.load(sys.stdin)), ensure_ascii=False))
    except (ValueError, KeyError, TypeError, RecursionError):
        sys.exit("Invalid prompt parts. Check explicit tokens, targets and byte limit.")

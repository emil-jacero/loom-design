"""PROTOTYPE. Compare two Messages API requests the way a prompt cache does."""
import json


def _strip(block):
    if isinstance(block, dict):
        return {k: v for k, v in block.items() if k != "cache_control"}
    return block


def _bytes(value):
    # The order of the keys is kept: a cache compares what was sent.
    return json.dumps(value, ensure_ascii=False).encode()


def _message_blocks(message):
    content = message["content"]
    if isinstance(content, str):
        content = [{"type": "text", "text": content}]
    return [(_bytes([message["role"], _strip(b)]), "cache_control" in b) for b in content]


def blocks_of(req):
    """The blocks of a request in the order of the cache: tools, system, messages.

    Each is (its bytes without the cache marker, whether it has a marker).
    """
    system = req.get("system") or []
    if isinstance(system, str):
        system = [{"type": "text", "text": system}]
    out = [(_bytes(_strip(t)), "cache_control" in t) for t in req.get("tools") or []]
    out += [(_bytes(_strip(s)), "cache_control" in s) for s in system]
    for m in req["messages"]:
        out += _message_blocks(m)
    return out


def _system(req):
    return [b for b, _ in blocks_of({"system": req.get("system"), "messages": []})]


def message_list(req):
    return [b for m in req["messages"] for b, _ in _message_blocks(m)]


def first_change(before, now):
    """Name the first thing that differs from the call before, or None when now only adds to it.

    The names are those of Anthropic's cache diagnostics, plus settings_changed,
    which Anthropic answers with "unavailable".
    """
    if before["model"] != now["model"]:
        return "model_changed"
    if [_bytes(_strip(t)) for t in before.get("tools") or []] != [_bytes(_strip(t)) for t in now.get("tools") or []]:
        return "tools_changed"
    if _system(before) != _system(now):
        return "system_changed"
    old, new = message_list(before), message_list(now)
    if new[:len(old)] != old:
        return "messages_changed"
    for key in ("thinking", "output_config", "tool_choice"):
        if before.get(key) != now.get(key):
            return "settings_changed"
    return None

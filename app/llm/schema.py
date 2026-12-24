"""JSON Schema preparation for structured LLM outputs."""

from typing import Any


def prepare_schema(schema_model: type[Any], *, strict: bool = True) -> dict[str, Any]:
    """Convert a Pydantic model's JSON schema into a flat, strict-friendly schema.

    Inlines ``$defs``/``$ref``, strips ``title``/``default``/``examples``, and for
    strict mode marks every property as required and sets
    ``additionalProperties: false`` on every object.
    """
    raw = schema_model.model_json_schema()
    defs = raw.get("$defs", {})
    return _clean(raw, defs, strict)


def _clean(node: Any, defs: dict[str, Any], strict: bool) -> Any:
    if isinstance(node, list):
        return [_clean(item, defs, strict) for item in node]
    if not isinstance(node, dict):
        return node

    if "$ref" in node:
        ref_key = str(node["$ref"]).split("/")[-1]
        if ref_key in defs:
            return _clean(defs[ref_key], defs, strict)

    result: dict[str, Any] = {}
    for key, value in node.items():
        if key in ("title", "default", "examples", "$defs", "additionalProperties"):
            continue
        if key == "properties" and isinstance(value, dict):
            result[key] = {k: _clean(v, defs, strict) for k, v in value.items()}
        elif key == "items":
            result[key] = _clean(value, defs, strict)
        elif key in ("anyOf", "oneOf", "allOf"):
            result[key] = _clean(value, defs, strict)
        else:
            result[key] = value

    if result.get("type") == "object":
        props = result.get("properties", {})
        if strict:
            result["required"] = list(props)
            result["additionalProperties"] = False
        elif not props:
            result["required"] = []
    return result

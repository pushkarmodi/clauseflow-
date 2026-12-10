import os

MODEL_ENV = "CLAUDE_MODEL"
KEY_ENV = "ANTHROPIC_API_KEY"


class MissingKey(RuntimeError):
    pass


def have_key() -> bool:
    return bool(os.environ.get(KEY_ENV))


def make_client():
    if not have_key():
        raise MissingKey(f"{KEY_ENV} is not set; LLM stages cannot run.")
    import anthropic
    return anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment


def resolve_model(client, cfg_model: str | None = None) -> str:
    if os.environ.get(MODEL_ENV):
        return os.environ[MODEL_ENV]
    if cfg_model:
        return cfg_model
    models = [m for m in client.models.list(limit=100).data if "sonnet" in m.id.lower()]
    if not models:
        raise RuntimeError("No Sonnet model found via the models API; set CLAUDE_MODEL.")
    return max(models, key=lambda m: m.created_at).id


def call_tool(client, model: str, system: str, user: str, tool_name: str, schema: dict, max_tokens: int = 4096) -> dict:
    """Force a structured JSON answer through a single tool with the given JSON schema."""
    resp = client.messages.create(
        model=model, max_tokens=max_tokens, system=system,
        tools=[{"name": tool_name, "description": "Return the structured result.", "input_schema": schema}],
        tool_choice={"type": "tool", "name": tool_name},
        messages=[{"role": "user", "content": user}],
    )
    for block in resp.content:
        if getattr(block, "type", None) == "tool_use":
            return block.input
    raise RuntimeError("Model returned no tool_use block")

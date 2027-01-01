import os

FAST_MODEL = os.environ.get("FAST_MODEL", "anthropic:claude-haiku-5-5")
REASONING_MODEL = os.environ.get("REASONING_MODEL", "anthropic:claude-sonnet-5-5")
PLANNING_MODEL = os.environ.get("PLANNING_MODEL", "anthropic:claude-opus-5-5")


def without_provider(model: str) -> str:
    return model.split(":", 1)[-1]


def para_litellm(model: str) -> str:
    return model.replace(":", "/", 1)

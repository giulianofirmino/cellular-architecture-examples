from __future__ import annotations

INSTALL = "pip install -r agentic/requirements.txt"


class Missing:
    def __init__(self, name: str):
        self._name = name

    def __getattr__(self, attr):
        return Missing(f"{self._name}.{attr}")

    def __call__(self, *args, **kwargs):
        return Missing(f"{self._name}()")

    def _fail(self, *args):
        raise NotImplementedError(f"{self._name}: framework not installed ({INSTALL})")

    __await__ = __iter__ = __enter__ = __getitem__ = __str__ = _fail

    def __or__(self, other):
        return Missing(f"{self._name} | ...")

    __ror__ = __or__

    def __repr__(self):
        return f"<missing {self._name}>"


def tool(*args, **kwargs):
    if len(args) == 1 and callable(args[0]) and not kwargs:
        return args[0]
    return lambda f: f


def __getattr__(name):
    return Missing(name)

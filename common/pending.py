class Pending:
    def __init__(self, name: str, description: str = ""):
        self._name, self._description = name, description

    def __getattr__(self, attr):
        return Pending(f"{self._name}.{attr}", self._description)

    def __call__(self, *args, **kwargs):
        raise NotImplementedError(f"{self._name}: to be implemented ({self._description})")

    def __repr__(self):
        return f"<pending {self._name}>"


def pending(name: str, description: str = "") -> Pending:
    return Pending(name, description)

"""Run with: python -m uvicorn examples.custom_app:app --no-access-log"""
from app.main import create_app
from app.plugins.ports import Plugins
from app.retrieval.planning import AliasPlanner


class NumberGuard:
    """An example deterministic check. Numbers alone do not prove semantic support."""
    def accepts(self, question, proposed, sources):
        import re
        def numbers(x):
            return set(re.findall(r"\d+(?:[.,]\d+)*", x))
        return all(numbers(c.text) <= numbers(c.quote) for c in proposed.claims)


plugins = Plugins(planner=AliasPlanner({"sz": "size", "ship": "giao hàng"}),
                  verifier=NumberGuard())
app = create_app(plugins=plugins)

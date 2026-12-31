"""A problem with what the user gave, named by a key of strings.TEXTS so that the page can say it in either language."""
from strings import TEXTS


class InputError(ValueError):
    def __init__(self, key, **values):
        self.key, self.values = key, values
        super().__init__(TEXTS[key][0].format(**values))

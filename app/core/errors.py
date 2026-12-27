class Problem(Exception):
    """Only explicit, non-sensitive error codes may leave this boundary."""

    def __init__(self, status: int, code: str):
        self.status = status
        self.code = code
        super().__init__(code)


class ProviderError(Problem):
    def __init__(self, code: str = "provider_unavailable", retryable: bool = True):
        self.retryable = retryable
        super().__init__(503, code)

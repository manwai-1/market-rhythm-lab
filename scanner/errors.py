"""Scanner errors. ``exit_code`` is what the CLI returns."""


class ScannerError(Exception):
    def __init__(self, message: str, exit_code: int = 2) -> None:
        super().__init__(message)
        self.exit_code = exit_code

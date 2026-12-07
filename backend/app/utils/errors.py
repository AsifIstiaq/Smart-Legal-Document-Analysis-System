class ApiError(Exception):
    def __init__(self, message, status=400, code=None, details=None):
        super().__init__(message)
        self.message, self.status, self.code, self.details = message, status, code or "error", details

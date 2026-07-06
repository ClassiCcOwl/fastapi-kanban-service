from fastapi import HTTPException, status


class NotFoundException(HTTPException):
    def __init__(self, detail: str = "Resource not found"):
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


class PermissionDenied(HTTPException):
    def __init__(self, detail: str = "Permission denied"):
        super().__init__(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


class ValidationError(Exception):
    def __init__(self, detail: str = "Validation error"):
        self.detail = detail
        self.status_code = status.HTTP_400_BAD_REQUEST
        super().__init__(status.HTTP_400_BAD_REQUEST)

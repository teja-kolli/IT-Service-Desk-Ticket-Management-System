from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    """Return consistent API error envelopes."""
    response = exception_handler(exc, context)
    if response is None:
        return None

    detail = response.data
    if isinstance(detail, dict) and set(detail) == {"detail"}:
        message = str(detail["detail"])
    elif isinstance(detail, dict):
        message = "Validation failed."
    elif isinstance(detail, list):
        message = " ".join(str(item) for item in detail)
    else:
        message = str(detail)

    response.data = {
        "success": False,
        "message": message,
        "errors": detail,
        "status_code": response.status_code,
    }
    return response

from rest_framework.exceptions import APIException

class InsufficientCreditsError(APIException):
    status_code = 402
    default_detail = 'Insufficient credits.'
    default_code = 'insufficient_credits'

class InsufficientStockError(APIException):
    status_code = 409
    default_detail = 'Insufficient stock.'
    default_code = 'insufficient_stock'

class SafetyBlockedError(APIException):
    status_code = 403
    default_detail = 'Message blocked due to safety concerns.'
    default_code = 'safety_blocked'
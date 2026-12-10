"""One log line per request.

Never log Field values, Occurrences, Reasons, filenames, request bodies or
exception messages: Reasons and messages can quote values, so they count as PHI.
Endpoints pass outcomes here through request.state (user_id, needs_review,
failure_type); everything else comes from the request scope.
"""

import logging
import time
import uuid

from fastapi import Request

logger = logging.getLogger("app.requests")
logger.setLevel(logging.INFO)
# Root logs only warnings by default, so without its own handler this line
# would never reach the function's stderr.
logger.addHandler(logging.StreamHandler())


def _flag(value) -> str:
    return "-" if value is None else str(value).lower()


async def log_request(request: Request, call_next):
    started = time.perf_counter()
    status = 500
    raised = None
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    except Exception as error:
        raised = type(error).__name__
        raise
    finally:
        route = request.scope.get("route")
        failure_type = getattr(request.state, "failure_type", None) or raised
        logger.info(
            "request_id=%s user_id=%s method=%s route=%s status=%d latency_ms=%d needs_review=%s failure_type=%s",
            uuid.uuid4().hex,
            getattr(request.state, "user_id", None) or "-",
            request.method,
            route.path if route else "unmatched",
            status,
            (time.perf_counter() - started) * 1000,
            _flag(getattr(request.state, "needs_review", None)),
            failure_type or "-",
        )

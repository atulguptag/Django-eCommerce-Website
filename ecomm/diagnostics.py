"""Private deployment logs. Omit SQL, credentials, form values and exception text."""
import logging
import re
import traceback
from pathlib import Path

from django.db import DatabaseError


def database_failure(error):
    """Summarize driver failures even when connecting failed before a SQLSTATE."""
    state = getattr(error.__cause__, "sqlstate", None)
    if state:
        return f"sqlstate={state}"
    message = str(error).lower()
    for fragment, reason in (
        ("authentication failed", "authentication"),
        ("does not exist", "database-or-role-missing"),
        ("could not translate host", "dns"),
        ("failed to resolve host", "dns"),
        ("connection refused", "connection-refused"),
        ("timeout", "timeout"),
        ("timed out", "timeout"),
        ("too many clients", "connection-limit"),
        ("ssl", "tls"),
        ("certificate", "tls"),
        ("no such file or directory", "missing-socket"),
    ):
        if fragment in message:
            return f"reason={reason}"
    return "reason=unknown"


class RequestErrorFormatter(logging.Formatter):
    def format(self, record):
        request = getattr(record, "request", None)
        request_id = request.headers.get("X-Railway-Request-Id", "") if request else ""
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", request_id):
            request_id = "-"
        route = getattr(getattr(request, "resolver_match", None), "route", None)
        status = getattr(record, "status_code", "-")
        summary = f"ERROR request_id={request_id} status={status} route=/{route or ''}"
        if not record.exc_info:
            return summary
        _, error, tb = record.exc_info
        summary += f" error={type(error).__name__}"
        if isinstance(error, DatabaseError):
            summary += " " + database_failure(error)
        # File and line numbers are useful without raw errors or local variables.
        lines = [summary]
        for frame in traceback.extract_tb(tb):
            filename = "/".join(Path(frame.filename).parts[-2:])
            lines.append(f"  {filename}:{frame.lineno} in {frame.name}")
        return "\n".join(lines)

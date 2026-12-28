"""One UTC clock for a complete review, injectable in offline tests and reports."""
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import date, datetime, time, timezone

_instant = ContextVar("studio_review_time", default=None)


def now():
    return _instant.get() or datetime.now(timezone.utc)


def today():
    return now().date()


@contextmanager
def at(as_of=None):
    """Bind nested calls to the same instant. No backdating option on the action CLI."""
    if as_of is None:
        stamp = now()
    else:
        day = date.fromisoformat(as_of) if isinstance(as_of, str) else as_of
        if type(day) is not date or (isinstance(as_of,str) and day.isoformat()!=as_of):
            raise ValueError("as_of requires a calendar date in YYYY-MM-DD format.")
        stamp = datetime.combine(day, time.min, tzinfo=timezone.utc)
    token = _instant.set(stamp)
    try:
        yield stamp.date()
    finally:
        _instant.reset(token)

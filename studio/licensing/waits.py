"""Aggregate elapsed calendar days in an authorized studio scoping snapshot."""
from datetime import date
from statistics import median

from . import scope


def _interval(histories, start, stop, cutoff):
    completed, ages = [], []
    for events in histories:
        if start not in events:
            continue
        if stop in events:
            completed.append((events[stop] - events[start]).days)
        else:
            ages.append((cutoff - events[start]).days)
    return dict(completed=len(completed),
                median_days=median(completed) if completed else None,
                missing_endpoint=len(ages),
                median_age_days=median(ages) if ages else None,
                max_age_days=max(ages, default=None))


def review(snapshot):
    """Read only. A missing endpoint says nothing about why the record ends."""
    checked = scope.review(snapshot,strict=True)
    cutoff = date.fromisoformat(checked["as_of"])
    # Scope rejects conflicting records and verifies chronological order first.
    groups = {row["group"]: row["events"] for row in snapshot["records"]}
    histories = [{stage: date.fromisoformat(event["on"]) for stage, event in events.items()}
                 for events in groups.values()]
    stages = scope.FUNNEL[:4]
    intervals = {f"{start}_to_{stop}": _interval(histories, start, stop, cutoff)
                 for start, stop in zip(stages, stages[1:])}
    return dict(namespace=checked["namespace"], campaign=checked["campaign"],
                as_of=checked["as_of"], groups=len(groups), duplicates=checked["duplicates"],
                intervals=intervals,
                scope_to_acceptance=_interval(histories, "scope_confirmed", "accepted_delivery", cutoff),
                seller_quote_to_signed=_interval(histories, "seller_quote", "signed", cutoff),
                human_review_only=True, sending_enabled=False, clearance_granted=False,
                automatic_activation=False)

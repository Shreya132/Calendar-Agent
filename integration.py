
from datetime import datetime, timedelta


def normalize_event(event):
    """
    Standardize event information so that
    AI and Google Calendar modules use
    the same event structure.
    """

    if not isinstance(event, dict):
        raise TypeError("Event must be a dictionary.")

    normalized = {
        "title": event.get("title"),
        "date": event.get("date"),
        "start_time": event.get("start_time"),
        "duration_minutes": event.get("duration_minutes"),
        "end_time": event.get("end_time"),
        "description": event.get("description"),
        "location": event.get("location"),
        "status": "incomplete",
        "missing_fields": []
    }

    # Clean text fields
    for field in ["title", "description", "location"]:
        value = normalized[field]
        if isinstance(value, str):
            normalized[field] = value.strip() or None

    # Identify missing required fields
    required_fields = [
        "title",
        "date",
        "start_time",
        "duration_minutes"
    ]

    missing = [
        field for field in required_fields
        if normalized[field] is None
        or normalized[field] == ""
    ]

    normalized["missing_fields"] = missing

    if missing:
        return normalized

    # Validate date
    event_date = datetime.strptime(
        normalized["date"], "%Y-%m-%d"
    ).date()

    # Validate start time
    start = datetime.strptime(
        normalized["start_time"], "%H:%M"
    )

    duration = normalized["duration_minutes"]

    if isinstance(duration, bool):
        raise ValueError("Invalid event duration.")

    duration = int(duration)

    if duration <= 0:
        raise ValueError("Duration must be positive.")

    normalized["duration_minutes"] = duration

    # Calculate end time
    end = start + timedelta(minutes=duration)

    normalized["end_time"] = end.strftime("%H:%M")
    normalized["status"] = "complete"

    return normalized


def validate_shared_event(event):
    """
    Validate a normalized event before
    sending it to the calendar module.
    """

    errors = []

    try:
        normalized = normalize_event(event)
    except (TypeError, ValueError, OverflowError):
        return ["Invalid event information."]

    if normalized["missing_fields"]:
        errors.append(
            "Missing fields: "
            + ", ".join(normalized["missing_fields"])
        )

    return errors

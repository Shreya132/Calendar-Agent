
from datetime import datetime, timedelta

from agent import process_request, get_followup_question
from calendar_operations import create_event


def normalize_event(event):
    """Standardize event information."""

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

    for field in ["title", "description", "location"]:
        value = normalized[field]
        if isinstance(value, str):
            normalized[field] = value.strip() or None

    required_fields = [
        "title", "date", "start_time", "duration_minutes"
    ]

    missing = [
        field for field in required_fields
        if normalized[field] is None
        or normalized[field] == ""
    ]

    normalized["missing_fields"] = missing

    if missing:
        return normalized

    # Validate date and time
    datetime.strptime(normalized["date"], "%Y-%m-%d")
    start = datetime.strptime(normalized["start_time"], "%H:%M")

    duration = normalized["duration_minutes"]

    if isinstance(duration, bool):
        raise ValueError("Invalid event duration.")

    duration = int(duration)

    if duration <= 0:
        raise ValueError("Duration must be positive.")

    normalized["duration_minutes"] = duration

    end = start + timedelta(minutes=duration)

    normalized["end_time"] = end.strftime("%H:%M")
    normalized["status"] = "complete"

    return normalized


def validate_shared_event(event):
    """Validate an event before sending it to Google Calendar."""

    try:
        normalized = normalize_event(event)
    except (TypeError, ValueError, OverflowError):
        return ["Invalid event information."]

    if normalized["missing_fields"]:
        return [
            "Missing fields: "
            + ", ".join(normalized["missing_fields"])
        ]

    return []


def handle_calendar_request(user_message, pending_event=None):
    """
    Connect Gemini AI with Google Calendar.

    1. Extract event information.
    2. Normalize and validate it.
    3. Ask follow-up questions if information is missing.
    4. Create the Google Calendar event when complete.
    """

    try:
        # Step 1: AI processes the request
        ai_event = process_request(
            user_message,
            pending_event
        )

        # Step 2: Normalize event details
        event = normalize_event(ai_event)

        # Step 3: Check missing information
        if event["missing_fields"]:
            return {
                "status": "incomplete",
                "event": event,
                "question": get_followup_question(event)
            }

        # Step 4: Validate event
        errors = validate_shared_event(event)

        if errors:
            return {
                "status": "error",
                "message": "; ".join(errors)
            }

        # Step 5: Prepare Google Calendar datetime values
        start_datetime = (
            f"{event['date']}T{event['start_time']}:00"
        )

        end_datetime = (
            f"{event['date']}T{event['end_time']}:00"
        )

        # Step 6: Create event in Google Calendar
        created_event = create_event(
            title=event["title"],
            start_datetime=start_datetime,
            end_datetime=end_datetime,
            description=event.get("description") or ""
        )

        return {
            "status": "success",
            "event": created_event,
            "message": "Event created successfully in Google Calendar."
        }

    except Exception as error:
        return {
            "status": "error",
            "message": str(error)
        }

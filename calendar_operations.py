
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from test_connection import authenticate_google_calendar

IST = ZoneInfo("Asia/Kolkata")


def parse_datetime(value):
    """Convert an ISO datetime string into an IST-aware datetime."""

    if isinstance(value, str):
        value = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

    if value.tzinfo is None:
        value = value.replace(tzinfo=IST)

    return value.astimezone(IST)


def format_event(event):
    """Return a clean event dictionary for other modules."""

    start = event["start"].get(
        "dateTime", event["start"].get("date")
    )

    end = event["end"].get(
        "dateTime", event["end"].get("date")
    )

    if "T" in start:
        start = parse_datetime(start).isoformat()

    if "T" in end:
        end = parse_datetime(end).isoformat()

    return {
        "event_id": event["id"],
        "title": event.get("summary", "Untitled"),
        "description": event.get("description", ""),
        "start": start,
        "end": end,
        "all_day": "date" in event["start"]
    }


def view_events(max_results=20):
    """Return upcoming events as a list of dictionaries."""

    service = authenticate_google_calendar()

    result = service.events().list(
        calendarId="primary",
        maxResults=max_results,
        singleEvents=True,
        orderBy="startTime",
        timeMin=datetime.now(IST).isoformat()
    ).execute()

    return [
        format_event(event)
        for event in result.get("items", [])
    ]


def create_event(title, start_datetime, end_datetime,
                 description=""):
    """Create an event using ISO datetime strings."""

    if not title or not title.strip():
        raise ValueError("Event title cannot be empty.")

    start = parse_datetime(start_datetime)
    end = parse_datetime(end_datetime)

    if end <= start:
        raise ValueError("End time must be later than start time.")

    service = authenticate_google_calendar()

    event = {
        "summary": title.strip(),
        "description": description,
        "start": {
            "dateTime": start.isoformat(),
            "timeZone": "Asia/Kolkata"
        },
        "end": {
            "dateTime": end.isoformat(),
            "timeZone": "Asia/Kolkata"
        }
    }

    created = service.events().insert(
        calendarId="primary",
        body=event
    ).execute()

    return format_event(created)


def update_event(event_id, title=None, start_datetime=None,
                 end_datetime=None, description=None):
    """Update only the supplied fields of an existing event.

    None means keep the existing value.
    An empty description string clears the description.
    """

    if not event_id:
        raise ValueError("Event ID is required.")

    service = authenticate_google_calendar()

    event = service.events().get(
        calendarId="primary",
        eventId=event_id
    ).execute()

    if title is not None:
        if not title.strip():
            raise ValueError("Event title cannot be empty.")
        event["summary"] = title.strip()

    if description is not None:
        event["description"] = description

    if start_datetime is not None or end_datetime is not None:

        if "dateTime" not in event["start"]:
            raise ValueError(
                "Updating all-day event dates is not supported yet."
            )

        current_start = parse_datetime(
            event["start"]["dateTime"]
        )

        current_end = parse_datetime(
            event["end"]["dateTime"]
        )

        duration = current_end - current_start

        new_start = (
            parse_datetime(start_datetime)
            if start_datetime is not None
            else current_start
        )

        new_end = (
            parse_datetime(end_datetime)
            if end_datetime is not None
            else new_start + duration
        )

        if end_datetime is not None and start_datetime is None:
            new_end = parse_datetime(end_datetime)

        if end_datetime is None and start_datetime is not None:
            new_end = new_start + duration

        if new_end <= new_start:
            raise ValueError(
                "End time must be later than start time."
            )

        event["start"] = {
            "dateTime": new_start.isoformat(),
            "timeZone": "Asia/Kolkata"
        }

        event["end"] = {
            "dateTime": new_end.isoformat(),
            "timeZone": "Asia/Kolkata"
        }

    updated = service.events().update(
        calendarId="primary",
        eventId=event_id,
        body=event
    ).execute()

    return format_event(updated)


def delete_event(event_id):
    """Delete an event using its Google Calendar event ID."""

    if not event_id:
        raise ValueError("Event ID is required.")

    service = authenticate_google_calendar()

    service.events().delete(
        calendarId="primary",
        eventId=event_id
    ).execute()

    return {
        "success": True,
        "event_id": event_id,
        "message": "Event deleted successfully."
    }

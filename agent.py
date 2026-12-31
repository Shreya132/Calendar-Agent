
import os
import json
import re
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from google import genai

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
TIMEZONE = ZoneInfo("Asia/Kolkata")

client = genai.Client(api_key=API_KEY) if API_KEY else None


def current_datetime():
    return datetime.now(TIMEZONE)


def empty_event():
    return {
        "title": None,
        "date": None,
        "start_time": None,
        "duration_minutes": None,
        "end_time": None,
        "description": None,
        "location": None,
        "status": "incomplete",
        "missing_fields": []
    }


def parse_time(text):
    """Extract a time such as 3 PM, 3:30pm or 15:00."""

    text = text.lower().strip()

    match = re.search(
        r'\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b',
        text
    )

    if match:
        hour = int(match.group(1))
        minute = int(match.group(2) or 0)
        period = match.group(3)

        if period == "pm" and hour != 12:
            hour += 12
        elif period == "am" and hour == 12:
            hour = 0

        return f"{hour:02d}:{minute:02d}"

    match = re.search(r'\b([01]?\d|2[0-3]):([0-5]\d)\b', text)

    if match:
        return f"{int(match.group(1)):02d}:{match.group(2)}"

    return None


def parse_time_range(text):
    """
    Extract a start and end time.

    Supported examples:
    3 PM to 4 PM
    3:30 PM - 4:30 PM
    15:00 to 16:00
    9 AM to 11 AM
    3 to 4 PM
    """

    pattern = (
        r'\b(\d{1,2})(?::([0-5]\d))?\s*(am|pm)?'
        r'\s*(?:-|to|until)\s*'
        r'(\d{1,2})(?::([0-5]\d))?\s*(am|pm)?\b'
    )

    match = re.search(pattern, text.lower())

    if not match:
        return None

    h1, m1, p1, h2, m2, p2 = match.groups()

    m1 = int(m1 or 0)
    m2 = int(m2 or 0)

    # Support shared AM/PM notation: 3 to 4 PM.
    if p1 is None and p2 is not None:
        p1 = p2
    elif p2 is None and p1 is not None:
        p2 = p1

    def convert_time(hour, minute, period):
        hour = int(hour)

        if period:
            if not 1 <= hour <= 12:
                raise ValueError("Invalid AM/PM hour.")

            if period == "pm" and hour != 12:
                hour += 12
            elif period == "am" and hour == 12:
                hour = 0

        elif not 0 <= hour <= 23:
            raise ValueError("Invalid 24-hour time.")

        return f"{hour:02d}:{minute:02d}"

    try:
        start_time = convert_time(h1, m1, p1)
        end_time = convert_time(h2, m2, p2)

        start = datetime.strptime(start_time, "%H:%M")
        end = datetime.strptime(end_time, "%H:%M")

        # Support events crossing midnight.
        if end <= start:
            end += timedelta(days=1)

        duration = int((end - start).total_seconds() // 60)

        return start_time, end_time, duration

    except ValueError:
        return None

def parse_duration(text):
    """Extract duration such as one hour, 1 hour or 30 minutes."""

    text = text.lower()

    number_words = {
        "one": 1,
        "two": 2,
        "three": 3,
        "four": 4,
        "five": 5,
        "half": 0.5
    }

    match = re.search(
        r'\b(one|two|three|four|five|half|\d+(?:\.\d+)?)\s*'
        r'(hours?|hrs?|minutes?|mins?)\b',
        text
    )

    if not match:
        return None

    value_text = match.group(1)
    unit = match.group(2)

    value = number_words.get(value_text)

    if value is None:
        value = float(value_text)

    if unit.startswith(("hour", "hr")):
        return int(value * 60)

    return int(value)



def parse_date(text):
    """Extract relative, ISO, numeric and month-name dates."""

    now = current_datetime()
    today = now.date()
    text = text.lower().strip()

    # Relative dates
    if re.search(r'\bday after tomorrow\b', text):
        return (today + timedelta(days=2)).isoformat()

    if re.search(r'\btomorrow\b', text):
        return (today + timedelta(days=1)).isoformat()

    if re.search(r'\btoday\b', text):
        return today.isoformat()

    # ISO date: 2027-01-03
    iso_match = re.search(
        r'\b(\d{4}-\d{2}-\d{2})\b',
        text
    )

    if iso_match:
        try:
            return datetime.strptime(
                iso_match.group(1),
                "%Y-%m-%d"
            ).date().isoformat()
        except ValueError:
            return None

    # Numeric dates: 03.01.2027 or 03/01/2027
    numeric_match = re.search(
        r'\b(\d{1,2})[./-](\d{1,2})[./-](\d{4})\b',
        text
    )

    if numeric_match:
        day, month, year = map(int, numeric_match.groups())

        try:
            return datetime(
                year, month, day
            ).date().isoformat()
        except ValueError:
            return None

    months = (
        "january|february|march|april|may|june|july|"
        "august|september|october|november|december|"
        "jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec"
    )

    patterns = [
        rf'\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({months})'
        rf'(?:,?\s+(\d{{4}}))?\b',

        rf'\b({months})\s+(\d{{1,2}})(?:st|nd|rd|th)?'
        rf'(?:,?\s+(\d{{4}}))?\b'
    ]

    for index, pattern in enumerate(patterns):

        match = re.search(pattern, text)

        if not match:
            continue

        if index == 0:
            day = int(match.group(1))
            month_text = match.group(2)
            year = int(match.group(3)) if match.group(3) else today.year

        else:
            month_text = match.group(1)
            day = int(match.group(2))
            year = int(match.group(3)) if match.group(3) else today.year

        try:
            month = datetime.strptime(
                month_text[:3],
                "%b"
            ).month

            result = datetime(
                year, month, day
            ).date()

            # If year is not specified and date has passed,
            # use the next year.
            if not match.group(3) and result < today:
                result = datetime(
                    today.year + 1,
                    month,
                    day
                ).date()

            return result.isoformat()

        except ValueError:
            return None

    return None


def ask_gemini(user_message):
    """Ask Gemini to extract event information."""

    if client is None:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Add it to your .env file."
        )

    now = current_datetime()

    prompt = f"""
You are an AI calendar event extraction assistant.

Current date and time: {now.isoformat()}
Timezone: Asia/Kolkata

Extract event information from the user's message.

Return ONLY valid JSON. Do not include markdown or explanations.

Required JSON format:
{{
    "title": null,
    "date": null,
    "start_time": null,
    "duration_minutes": null,
    "description": null,
    "location": null
}}

Rules:
1. Extract the event title.
2. Convert relative dates such as tomorrow and today into YYYY-MM-DD.
3. Convert times into 24-hour HH:MM format.
4. Convert duration into minutes.
5. If duration is not provided, use null.
6. If start time is not provided, use null.
7. If description or location is not provided, use null.
8. Never invent missing information.
9. Return only the JSON object.

User message: {user_message}
"""

    last_error = None

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=prompt
            )

            raw = response.text.strip()

            # Remove markdown code fences if Gemini returns them.
            raw = re.sub(r"^```(?:json)?\s*", "", raw)
            raw = re.sub(r"\s*```$", "", raw)

            return json.loads(raw)

        except Exception as error:
            last_error = error

            if attempt < 2:
                time.sleep(2 ** attempt)

    raise RuntimeError(f"Gemini request failed: {last_error}")


def calculate_missing_fields(event):
    missing = []

    if not event.get("title"):
        missing.append("title")

    if not event.get("date"):
        missing.append("date")

    if not event.get("start_time"):
        missing.append("start_time")

    if not event.get("duration_minutes"):
        missing.append("duration_minutes")

    return missing


def calculate_end_time(event):
    if not event.get("start_time"):
        return None

    if not event.get("duration_minutes"):
        return None

    start = datetime.strptime(
        event["start_time"],
        "%H:%M"
    )

    end = start + timedelta(
        minutes=int(event["duration_minutes"])
    )

    return end.strftime("%H:%M")


def prepare_event(event):
    """Set status, missing fields and end time."""

    event["missing_fields"] = calculate_missing_fields(event)

    if event["missing_fields"]:
        event["status"] = "incomplete"
        event["end_time"] = None
    else:
        event["end_time"] = calculate_end_time(event)
        event["status"] = "complete"

    return event



def parse_followup(user_message, previous_event):
    """Update an incomplete event using follow-up answers."""

    event = previous_event.copy()

    time_range = parse_time_range(user_message)

    if time_range:
        start_time, end_time, duration = time_range

        event["start_time"] = start_time
        event["end_time"] = end_time
        event["duration_minutes"] = duration

    else:
        parsed_time = parse_time(user_message)
        parsed_duration = parse_duration(user_message)

        if parsed_time:
            event["start_time"] = parsed_time

        if parsed_duration:
            event["duration_minutes"] = parsed_duration

    parsed_date = parse_date(user_message)

    if parsed_date:
        event["date"] = parsed_date

    return prepare_event(event)




def process_request(user_message, pending_event=None):
    """
    Extract a new event or update an existing incomplete event.
    """

    if pending_event:

        followup_time = parse_time(user_message)
        followup_duration = parse_duration(user_message)
        followup_date = parse_date(user_message)

        # Recognize a plain-text title when title is missing.
        missing_title = not pending_event.get("title")

        if (
            followup_time
            or followup_duration
            or followup_date
        ):
            return parse_followup(
                user_message,
                pending_event
            )

        elif missing_title and user_message.strip():

            event = pending_event.copy()

            event["title"] = user_message.strip()

            return prepare_event(event)

    # Extract a completely new event.
    extracted = ask_gemini(user_message)

    event = empty_event()

    for field in [
        "title",
        "date",
        "start_time",
        "duration_minutes",
        "description",
        "location"
    ]:
        event[field] = extracted.get(field)

    # Check for explicit time range.
    time_range = parse_time_range(user_message)

    if time_range:
        start_time, end_time, duration = time_range

        event["start_time"] = start_time
        event["duration_minutes"] = duration
        event["end_time"] = end_time

    if event["duration_minutes"] is not None:
        event["duration_minutes"] = int(
            event["duration_minutes"]
        )

    return prepare_event(event)


def get_followup_question(event):
    missing = event["missing_fields"]

    if "title" in missing:
        return "What is the title of the event?"

    if "date" in missing:
        return "What date would you like to schedule the event?"

    if "start_time" in missing and "duration_minutes" in missing:
        return (
            f"What time would you like to schedule the "
            f"{event['title']}, and how long should it be?"
        )

    if "start_time" in missing:
        return "What time would you like to schedule the event?"

    if "duration_minutes" in missing:
        return "How long should the event be?"

    return "Please provide the missing event details."


def format_event(event):
    """Return only the requested display fields."""

    output = {
        "title": event.get("title"),
        "date": event.get("date"),
        "start_time": event.get("start_time"),
        "end_time": event.get("end_time"),
        "description": event.get("description"),
        "location": event.get("location"),
        "status": event.get("status"),
        "missing_fields": event.get("missing_fields", [])
    }

    return json.dumps(output, indent=4)

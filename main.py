
import re
import json
from pathlib import Path
from datetime import datetime, timedelta

from agent import (
    process_request,
    format_event,
    get_followup_question,
    current_datetime,
    parse_time,
    parse_duration,
    parse_date,
    parse_time_range
)


# ==========================================
# CONFIGURATION
# ==========================================

EVENTS_FILE = Path(__file__).with_name("events.json")

booked_events = []
pending_event = None
pending_delete_event = None
pending_delete_matches = None


# ==========================================
# JSON STORAGE
# ==========================================

def load_events():
    """Load previously saved events from JSON."""

    if not EVENTS_FILE.exists():
        return []

    try:
        with open(EVENTS_FILE, "r", encoding="utf-8") as file:
            events = json.load(file)

        if not isinstance(events, list):
            raise ValueError("Events file must contain a JSON list.")

        return events

    except (json.JSONDecodeError, ValueError) as error:
        raise RuntimeError(
            f"Could not read events.json: {error}"
        )


def save_events(events):
    """Save all events to JSON."""

    temporary_file = EVENTS_FILE.with_suffix(".tmp")

    try:
        with open(temporary_file, "w", encoding="utf-8") as file:
            json.dump(
                events,
                file,
                indent=4,
                ensure_ascii=False
            )

        temporary_file.replace(EVENTS_FILE)

    except Exception:
        if temporary_file.exists():
            temporary_file.unlink()
        raise


# ==========================================
# EVENT TIME UTILITIES
# ==========================================

def get_event_interval(event):

    event_date = datetime.strptime(
        event["date"],
        "%Y-%m-%d"
    ).date()

    start_time = datetime.strptime(
        event["start_time"],
        "%H:%M"
    ).time()

    end_time = datetime.strptime(
        event["end_time"],
        "%H:%M"
    ).time()

    start = datetime.combine(event_date, start_time)
    end = datetime.combine(event_date, end_time)

    if end <= start:
        end += timedelta(days=1)

    return start, end


# ==========================================
# CONFLICT DETECTION
# ==========================================

def check_event_conflict(new_event, ignore_event=None):

    new_start, new_end = get_event_interval(new_event)

    for existing in booked_events:

        if existing is ignore_event:
            continue

        existing_start, existing_end = get_event_interval(existing)

        if new_start < existing_end and new_end > existing_start:
            return existing

    return None


# ==========================================
# DISPLAY FUNCTIONS
# ==========================================

def display_event(event):

    print("\nEvent Details:")
    print(format_event(event))


def display_all_events():

    if not booked_events:
        print("\nAI: You don't have any scheduled events.")
        return

    print("\n===================================")
    print("          SAVED EVENTS")
    print("===================================")

    for index, event in enumerate(booked_events, start=1):
        print(f"\nEvent {index}:")
        print(format_event(event))


# ==========================================
# DATE EXTRACTION FOR UPDATE AND VIEW
# ==========================================

def parse_update_date(text):
    """
    Extract a target date.

    Supports:
    2 January
    January 2
    2 Jan 2027
    2027-01-02
    today
    tomorrow
    day after tomorrow
    """

    text = text.lower()
    now = current_datetime()
    today = now.date()

    # Explicit ISO date.
    iso_match = re.search(
        r'\b\d{4}-\d{2}-\d{2}\b',
        text
    )

    if iso_match:
        try:
            return datetime.strptime(
                iso_match.group(),
                "%Y-%m-%d"
            ).date().isoformat()
        except ValueError:
            return None

    # Relative dates.
    if re.search(r'\bday after tomorrow\b', text):
        return (today + timedelta(days=2)).isoformat()

    if re.search(r'\btomorrow\b', text):
        return (today + timedelta(days=1)).isoformat()

    if re.search(r'\btoday\b', text):
        return today.isoformat()

    months = (
        "january|february|march|april|may|june|july|"
        "august|september|october|november|december|"
        "jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec"
    )

    patterns = [
        rf'\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({months})'
        rf'(?:\s+(\d{{4}}))?\b',

        rf'\b({months})\s+(\d{{1,2}})(?:st|nd|rd|th)?'
        rf'(?:,?\s+(\d{{4}}))?\b'
    ]

    for index, pattern in enumerate(patterns):

        match = re.search(pattern, text)

        if not match:
            continue

        if index == 0:
            day = int(match.group(1))
            month = match.group(2)
            year = int(match.group(3)) if match.group(3) else today.year

        else:
            month = match.group(1)
            day = int(match.group(2))
            year = int(match.group(3)) if match.group(3) else today.year

        try:
            month_number = datetime.strptime(
                month[:3],
                "%b"
            ).month

            result = datetime(
                year,
                month_number,
                day
            ).date()

            if not match.group(3) and result < today:
                result = datetime(
                    today.year + 1,
                    month_number,
                    day
                ).date()

            return result.isoformat()

        except ValueError:
            return None

    return None


# ==========================================
# NATURAL LANGUAGE EVENT VIEWING
# ==========================================

def view_events_by_request(user_message):
    """Display events based on natural-language requests."""

    message = user_message.lower().strip()

    if not re.search(
        r'\b(view|display|show|list)\b',
        message
    ):
        return False

    # Check whether a date was requested.
    requested_date = parse_update_date(message)

    # Display all events if no date is specified.
    if not requested_date:
        display_all_events()
        return True

    matching_events = [
        event for event in booked_events
        if event.get("date") == requested_date
    ]

    if not matching_events:

        print(
            f"\nAI: You don't have any scheduled events "
            f"on {requested_date}."
        )

        return True

    print("\n===================================")
    print("          MATCHING EVENTS")
    print("===================================")

    for index, event in enumerate(matching_events, start=1):

        print(f"\nEvent {index}:")
        print(format_event(event))

    return True


# ==========================================
# EVENT MANAGEMENT
# ==========================================

def save_event(event):
    """Add an event and persist it."""

    booked_events.append(event.copy())

    try:
        save_events(booked_events)

    except Exception:
        booked_events.pop()
        raise


def validate_event(event):

    try:

        event_date = datetime.strptime(
            event["date"],
            "%Y-%m-%d"
        ).date()

        today = current_datetime().date()

        if event_date < today:
            return "You cannot schedule an event in the past."

        start = datetime.strptime(
            event["start_time"],
            "%H:%M"
        )

        end = datetime.strptime(
            event["end_time"],
            "%H:%M"
        )

        duration = event.get("duration_minutes")

        if duration is None or int(duration) <= 0:
            return "Please provide a valid event duration."

        if end == start:
            return "The event duration must be greater than zero."

        return None

    except (ValueError, TypeError, KeyError):
        return "Please provide valid event date and time details."


# ==========================================
# UPDATE EXISTING EVENT
# ==========================================

def update_existing_event(user_message):
    """Update an existing event using natural language."""

    global pending_event

    message = user_message.lower()

    if not any(
        word in message
        for word in ["change", "update", "reschedule", "move"]
    ):
        return False

    # Find the existing event.
    matching_events = [
        event for event in booked_events
        if event["title"].lower() in message
    ]

    if not matching_events:

        print("\nAI: I couldn't find the event you want to update.")
        return True

    existing = max(
        matching_events,
        key=lambda event: len(event["title"])
    )

    # Extract updated details.
    time_range = parse_time_range(user_message)

    new_time = parse_time(user_message)
    new_duration = parse_duration(user_message)

    # Extract target date from update request.
    date_match = re.search(
        r'\b(?:to|for|on)\s+(.+)$',
        message
    )

    new_date = None

    if date_match:
        new_date = parse_update_date(date_match.group(1))

    # Also support direct relative date changes.
    if not new_date:
        new_date = parse_update_date(user_message)

    # Check whether any valid modification was provided.
    if not time_range and not new_time and not new_duration and not new_date:

        print(
            "\nAI: What new date, time or duration "
            "would you like?"
        )

        return True

    # Preserve original event details.
    updated_event = existing.copy()

    # Update date.
    if new_date:
        updated_event["date"] = new_date

    # Update time and duration.
    if time_range:

        start_time, end_time, duration = time_range

        updated_event["start_time"] = start_time
        updated_event["duration_minutes"] = duration

    else:

        if new_time:
            updated_event["start_time"] = new_time

        if new_duration:
            updated_event["duration_minutes"] = new_duration

    # Recalculate end time.
    start = datetime.strptime(
        updated_event["start_time"],
        "%H:%M"
    )

    end = start + timedelta(
        minutes=int(updated_event["duration_minutes"])
    )

    updated_event["end_time"] = end.strftime("%H:%M")

    updated_event["status"] = "complete"
    updated_event["missing_fields"] = []

    # Check conflicts.
    conflict = check_event_conflict(
        updated_event,
        ignore_event=existing
    )

    if conflict:

        print(
            f"\nAI: This time conflicts with '{conflict['title']}' "
            f"scheduled from {conflict['start_time']} "
            f"to {conflict['end_time']}."
        )

        return True

    # Validate updated event.
    validation_error = validate_event(updated_event)

    if validation_error:

        print(f"\nAI: {validation_error}")
        return True

    # Replace original event.
    index = booked_events.index(existing)

    booked_events[index] = updated_event

    try:
        save_events(booked_events)

    except Exception as error:

        booked_events[index] = existing

        print("\nAI: Unable to update the event.")
        print(f"Error: {error}")

        return True

    pending_event = None

    print("\nAI: Event updated successfully!")

    display_event(updated_event)

    return True


# ==========================================
# DELETE EXISTING EVENT
# ==========================================

def delete_existing_event(user_message):

    global pending_delete_event, pending_delete_matches

    message = user_message.lower().strip()

    # STEP 1: HANDLE DELETE CONFIRMATION

    if pending_delete_event is not None:

        if message in ["yes", "y", "confirm"]:

            event = pending_delete_event
            index = booked_events.index(event)

            try:

                booked_events.pop(index)
                save_events(booked_events)

                pending_delete_event = None
                pending_delete_matches = None

                print("\nAI: Event deleted successfully!")

                return True

            except Exception as error:

                booked_events.insert(index, event)

                print("\nAI: Unable to delete the event.")
                print(f"Error: {error}")

                return True

        elif message in ["no", "n", "cancel"]:

            pending_delete_event = None
            pending_delete_matches = None

            print("\nAI: Deletion cancelled.")

            return True

        else:

            print(
                "\nAI: Please type 'yes' to confirm "
                "or 'no' to cancel."
            )

            return True

    # STEP 2: HANDLE CLARIFICATION

    if pending_delete_matches is not None:

        matches = pending_delete_matches

        time_match = re.search(
            r'\b(\d{1,2}:\d{2})\s*(?:-|to)\s*(\d{1,2}:\d{2})\b',
            message
        )

        if time_match:

            start_time = time_match.group(1)
            end_time = time_match.group(2)

            matches = [
                event for event in matches
                if event["start_time"] == start_time
                and event["end_time"] == end_time
            ]

        else:

            selected_time = parse_time(message)

            if selected_time:

                matches = [
                    event for event in matches
                    if event["start_time"] == selected_time
                ]

            else:

                selected_date = parse_update_date(message)

                if selected_date:

                    matches = [
                        event for event in matches
                        if event["date"] == selected_date
                    ]

        if len(matches) == 1:

            pending_delete_event = matches[0]
            pending_delete_matches = None

            event = pending_delete_event

            print(
                f"\nAI: Are you sure you want to delete "
                f"'{event['title']}'?"
            )

            print(f"Date: {event['date']}")

            print(
                f"Time: {event['start_time']} - "
                f"{event['end_time']}"
            )

            print(
                "AI: Type 'yes' to confirm or 'no' to cancel."
            )

            return True

        elif len(matches) > 1:

            pending_delete_matches = matches

            print("\nAI: Multiple events still match.")

            for event in matches:

                print(
                    f"{event['title']} | {event['date']} | "
                    f"{event['start_time']} - {event['end_time']}"
                )

            print("\nAI: Please specify the exact date or time.")

            return True

        else:

            print("\nAI: No matching event found.")
            print("AI: Please provide the correct date or time.")

            return True

    # STEP 3: DETECT DELETE REQUEST

    delete_match = re.match(
        r'^\s*(?:please\s+)?(?:delete|remove|cancel)\s+(.+?)\s*$',
        message
    )

    if not delete_match:
        return False

    requested_title = delete_match.group(1).strip()

    requested_title = re.sub(
        r'^(?:the|a|an)\s+',
        '',
        requested_title
    )

    requested_title = re.sub(
        r'\s+',
        ' ',
        requested_title
    ).strip(" .!?")

    # Exact title matching.
    matching_events = [
        event for event in booked_events
        if event["title"].strip().casefold()
        == requested_title.casefold()
    ]

    if not matching_events:

        print(
            f"\nAI: No event found with the title "
            f"'{requested_title}'."
        )

        return True

    # STEP 4: HANDLE DUPLICATE TITLES

    if len(matching_events) > 1:

        pending_delete_matches = matching_events

        print("\nAI: Multiple events have this title.")

        for index, event in enumerate(matching_events, start=1):

            print(
                f"{index}. {event['title']} | "
                f"Date: {event['date']} | "
                f"Time: {event['start_time']} - "
                f"{event['end_time']}"
            )

        print(
            "\nAI: Please specify the date or time of the meeting."
        )

        return True

    # STEP 5: REQUEST CONFIRMATION

    pending_delete_event = matching_events[0]

    event = pending_delete_event

    print(
        f"\nAI: Are you sure you want to delete "
        f"'{event['title']}'?"
    )

    print(f"Date: {event['date']}")

    print(
        f"Time: {event['start_time']} - "
        f"{event['end_time']}"
    )

    print("AI: Type 'yes' to confirm or 'no' to cancel.")

    return True


# ==========================================
# MAIN EVENT HANDLER
# ==========================================


def handle_event(user_message):

    global pending_event

    # STEP 1: HANDLE VIEW REQUESTS
    if view_events_by_request(user_message):
        return

    # STEP 2: HANDLE EVENT DELETION
    if delete_existing_event(user_message):
        return

    # STEP 3: HANDLE EVENT UPDATES
    if not pending_event:
        if update_existing_event(user_message):
            return

    # STEP 4: PROCESS EVENT REQUEST
    try:

        event = process_request(
            user_message,
            pending_event
        )

        from datetime import date, datetime

        # STEP 5: CHECK PAST DATE
        event_date = None

        if event.get("date"):

            event_date = datetime.strptime(
                event["date"], "%Y-%m-%d"
            ).date()

            if event_date < date.today():

                print("\nAI: You cannot schedule an event in the past.")
                print("AI: Please provide a different date.")

                pending_event = event.copy()
                pending_event["date"] = None

                return

    except Exception as error:

        print("\nAI: Sorry, I couldn't process that request.")
        print(f"Error: {error}")
        print("Please try again.\n")

        return

    # STEP 6: CHECK MISSING INFORMATION
    if event["status"] == "incomplete":

        pending_event = event.copy()

        display_event(event)

        print("\nAI:", get_followup_question(event))

        return

    # STEP 7: VALIDATE EVENT
    validation_error = validate_event(event)

    if validation_error:

        pending_event = event.copy()

        print(f"\nAI: {validation_error}")

        return

    # STEP 8: CHECK EVENT CONFLICTS
    conflict = check_event_conflict(event)

    if conflict:

        print(
            f"\nAI: You already have '{conflict['title']}' "
            f"scheduled from {conflict['start_time']} "
            f"to {conflict['end_time']} on {conflict['date']}. "
            f"Please choose another time."
        )

        pending_event = event.copy()

        return

    # STEP 9: SAVE EVENT
    try:

        save_event(event)

    except Exception as error:

        pending_event = event.copy()

        print("\nAI: Unable to save the event.")
        print(f"Error: {error}")

        return

    # STEP 10: CLEAR PENDING EVENT
    pending_event = None

    print("\nAI: Event details are ready!")

    display_event(event)

    print("\nAI: Your event has been saved successfully!")


# ==========================================
# MAIN PROGRAM
# ==========================================

def main():

    global booked_events

    try:

        booked_events = load_events()

    except RuntimeError as error:

        print(f"\nAI: {error}")
        print("Please fix events.json before continuing.")

        return

    print("===================================")
    print("       AI CALENDAR ASSISTANT")
    print("===================================")

    print("\nTell me what event you want to schedule.")
    print("Type 'exit' to stop.\n")

    while True:

        user_message = input("You: ").strip()

        if user_message.lower() == "exit":

            print("\nAI: Goodbye!")

            break

        if not user_message:
            continue

        # Existing exact view command.
        if user_message.lower() == "view":

            display_all_events()

            continue

        handle_event(user_message)


if __name__ == "__main__":
    main()

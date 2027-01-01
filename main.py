
from datetime import datetime
from zoneinfo import ZoneInfo

from calendar_operations import (
    view_events,
    create_event,
    update_event,
    delete_event
)

IST = ZoneInfo("Asia/Kolkata")


def convert_input(date_value, time_value):
    dt = datetime.strptime(
        f"{date_value} {time_value}",
        "%d-%m-%Y %I:%M %p"
    )
    return dt.replace(tzinfo=IST).isoformat()


def show_events():

    events = view_events()

    if not events:
        print("\nNo upcoming events.")
        return []

    for i, event in enumerate(events, 1):
        start = event["start"]

        if event["all_day"]:
            display_time = start
        else:
            display_time = datetime.fromisoformat(
                start
            ).strftime("%d-%m-%Y %I:%M %p")

        print(f"\n{i}. {event['title']}")
        print("Date:", display_time)
        print("Description:", event["description"])

    return events


def main():

    while True:

        print("\n===== AI CALENDAR ASSISTANT =====")
        print("1. View Events")
        print("2. Create Event")
        print("3. Update Event")
        print("4. Delete Event")
        print("5. Exit")

        choice = input("\nChoose an option: ").strip()

        try:

            if choice == "1":
                show_events()

            elif choice == "2":

                title = input("Event title: ")
                date = input("Date (DD-MM-YYYY): ")
                start = input("Start time (9:00 AM): ")
                end = input("End time (10:00 AM): ")
                description = input("Description: ")

                result = create_event(
                    title,
                    convert_input(date, start),
                    convert_input(date, end),
                    description
                )

                print("\nCreated:", result["title"])

            elif choice == "3":

                events = show_events()

                if not events:
                    continue

                number = int(input("\nSelect event number: "))

                if not 1 <= number <= len(events):
                    print("Invalid selection.")
                    continue

                selected = events[number - 1]

                title = input("New title (blank to keep): ")
                description = input(
                    "New description (blank to keep, - to clear): "
                )

                new_date = input("New date (DD-MM-YYYY, blank to keep): ")
                new_start = input("New start time (blank to keep): ")
                new_end = input("New end time (blank to keep): ")

                start_datetime = None
                end_datetime = None

                if new_date or new_start or new_end:

                    if selected["all_day"]:
                        print("All-day event editing is not supported.")
                        continue

                    current_start = datetime.fromisoformat(
                        selected["start"]
                    )
                    current_end = datetime.fromisoformat(
                        selected["end"]
                    )

                    date_value = (
                        new_date if new_date
                        else current_start.strftime("%d-%m-%Y")
                    )

                    start_time = (
                        new_start if new_start
                        else current_start.strftime("%I:%M %p")
                    )

                    end_time = (
                        new_end if new_end
                        else current_end.strftime("%I:%M %p")
                    )

                    start_datetime = convert_input(
                        date_value, start_time
                    )

                    end_datetime = convert_input(
                        date_value, end_time
                    )

                result = update_event(
                    event_id=selected["event_id"],
                    title=title if title else None,
                    description=(
                        "" if description == "-"
                        else description if description else None
                    ),
                    start_datetime=start_datetime,
                    end_datetime=end_datetime
                )

                print("\nUpdated:", result["title"])

            elif choice == "4":

                events = show_events()

                if not events:
                    continue

                number = int(input("\nSelect event number: "))

                if not 1 <= number <= len(events):
                    print("Invalid selection.")
                    continue

                selected = events[number - 1]

                confirm = input(
                    f"Delete {selected['title']}? (yes/no): "
                )

                if confirm.lower() == "yes":
                    print(delete_event(selected["event_id"]))

            elif choice == "5":
                print("Goodbye!")
                break

            else:
                print("Invalid choice.")

        except Exception as error:
            print("\nOperation failed:", error)


if __name__ == "__main__":
    main()

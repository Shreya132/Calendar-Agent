import streamlit as st
from datetime import date, time, datetime

from integration import handle_calendar_request
from calendar_operations import (
    view_events,
    create_event,
    update_event,
    delete_event
)

st.set_page_config(
    page_title="AI Event Manager",
    page_icon="📅",
    layout="wide"
)

st.title("📅 Smart AI Event Management Calendar")
st.write("Your personal AI-powered event scheduling assistant.")

st.sidebar.title("Navigation")

menu = st.sidebar.radio(
    "Select an option",
    ["Dashboard", "Create Event", "Upcoming Events",
     "AI Assistant", "Manage Events"]
)


# Session state
if "pending_ai_event" not in st.session_state:
    st.session_state.pending_ai_event = None

if "ai_followup" not in st.session_state:
    st.session_state.ai_followup = ""


# Helper function
def load_events():
    return view_events()


# Dashboard
if menu == "Dashboard":

    st.header("Welcome to AI Event Manager!")

    try:
        events = load_events()

        col1, col2, col3 = st.columns(3)

        col1.metric("Upcoming Events", len(events))
        col2.metric(
            "Events Today",
            sum(
                1 for event in events
                if event["start"][:10] == str(date.today())
            )
        )
        col3.metric("Calendar Status", "Connected")

        st.subheader("Your Google Calendar")

        if events:
            st.dataframe(events, use_container_width=True)
        else:
            st.info("No upcoming events.")

    except Exception as error:
        st.error(f"Could not load Google Calendar: {error}")


# Create Event
elif menu == "Create Event":

    st.header("Create a New Event")

    with st.form("event_form"):

        title = st.text_input("Event Title")

        event_date = st.date_input(
            "Event Date",
            min_value=date.today()
        )

        start_time = st.time_input(
            "Start Time",
            value=time(15, 0)
        )

        end_time = st.time_input(
            "End Time",
            value=time(16, 0)
        )

        description = st.text_area("Event Description")

        submit = st.form_submit_button("Create Event")

        if submit:

            if not title.strip():
                st.warning("Please enter an event title.")

            else:
                start_dt = datetime.combine(event_date, start_time)
                end_dt = datetime.combine(event_date, end_time)

                if end_dt <= start_dt:
                    st.error("End time must be after start time.")

                else:
                    try:
                        event = create_event(
                            title=title,
                            start_datetime=start_dt.isoformat(),
                            end_datetime=end_dt.isoformat(),
                            description=description
                        )

                        st.success(
                            "Event created successfully in Google Calendar!"
                        )
                        st.json(event)

                    except Exception as error:
                        st.error(f"Event creation failed: {error}")


# Upcoming Events
elif menu == "Upcoming Events":

    st.header("📅 Upcoming Google Calendar Events")

    if st.button("Refresh Events"):
        st.rerun()

    try:
        events = view_events()

        if events:
            st.dataframe(events, use_container_width=True)
        else:
            st.info("No upcoming events found.")

    except Exception as error:
        st.error(f"Could not retrieve events: {error}")


# AI Assistant
elif menu == "AI Assistant":

    st.header("🤖 AI Scheduling Assistant")

    st.write(
        "Describe your event in natural language. "
        "Gemini will understand your request and add the event to Google Calendar."
    )

    if st.session_state.ai_followup:
        st.info(st.session_state.ai_followup)

    message = st.text_input(
        "Enter your request",
        placeholder="Schedule a team meeting tomorrow at 3 PM for 1 hour"
    )

    if st.button("Send Request"):

        if not message.strip():
            st.warning("Please enter your request.")

        else:
            try:
                result = handle_calendar_request(
                    message,
                    st.session_state.pending_ai_event
                )

                if result["status"] == "incomplete":

                    st.session_state.pending_ai_event = result["event"]
                    st.session_state.ai_followup = result["question"]

                    st.warning(result["question"])

                elif result["status"] == "success":

                    st.session_state.pending_ai_event = None
                    st.session_state.ai_followup = ""

                    st.success(
                        "Event successfully created in Google Calendar!"
                    )

                    st.json(result["event"])

                else:
                    st.error(result.get("message", "Unknown error"))

            except Exception as error:
                st.error(f"AI Assistant error: {error}")


# Manage Events
elif menu == "Manage Events":

    st.header("Manage Google Calendar Events")

    try:
        events = view_events()

        if not events:
            st.info("No upcoming events available to manage.")

        else:
            event_options = {
                f'{event["title"]} | {event["start"]}': event
                for event in events
            }

            selected_label = st.selectbox(
                "Select an event",
                list(event_options.keys())
            )

            selected_event = event_options[selected_label]

            st.subheader("Selected Event")
            st.json(selected_event)

            st.divider()
            st.subheader("Update Event")

            try:
                current_start = datetime.fromisoformat(
                    selected_event["start"]
                )
                current_end = datetime.fromisoformat(
                    selected_event["end"]
                )

                if selected_event["all_day"]:
                    st.info(
                        "Editing all-day events is not supported yet."
                    )

                else:
                    with st.form("update_event_form"):

                        new_title = st.text_input(
                            "Title",
                            value=selected_event["title"]
                        )

                        new_date = st.date_input(
                            "Date",
                            value=current_start.date()
                        )

                        new_start = st.time_input(
                            "Start Time",
                            value=current_start.time().replace(tzinfo=None)
                        )

                        new_end = st.time_input(
                            "End Time",
                            value=current_end.time().replace(tzinfo=None)
                        )

                        new_description = st.text_area(
                            "Description",
                            value=selected_event["description"]
                        )

                        update_button = st.form_submit_button(
                            "Update Event"
                        )

                        if update_button:

                            start_dt = datetime.combine(
                                new_date, new_start
                            )
                            end_dt = datetime.combine(
                                new_date, new_end
                            )

                            if end_dt <= start_dt:
                                st.error(
                                    "End time must be after start time."
                                )

                            elif not new_title.strip():
                                st.error("Title cannot be empty.")

                            else:
                                updated = update_event(
                                    event_id=selected_event["event_id"],
                                    title=new_title,
                                    start_datetime=start_dt.isoformat(),
                                    end_datetime=end_dt.isoformat(),
                                    description=new_description
                                )

                                st.success("Event updated successfully!")
                                st.json(updated)

            except Exception as error:
                st.error(f"Update failed: {error}")

            st.divider()
            st.subheader("Delete Event")

            confirm_delete = st.checkbox(
                "I confirm that I want to delete this event."
            )

            if st.button(
                "Delete Selected Event",
                disabled=not confirm_delete
            ):

                try:
                    result = delete_event(
                        selected_event["event_id"]
                    )

                    st.success(result["message"])
                    st.rerun()

                except Exception as error:
                    st.error(f"Deletion failed: {error}")

    except Exception as error:
        st.error(f"Could not load calendar events: {error}")



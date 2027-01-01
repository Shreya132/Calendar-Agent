import streamlit as st
from datetime import date, time
from agent import process_request, get_followup_question
# Page configuration
st.set_page_config(
    page_title="AI Event Manager",
    page_icon="📅",
    layout="wide"
)

# Application title
st.title("📅 Smart AI Event Management Calendar")
st.write("Your personal AI-powered event scheduling assistant.")

st.divider()

# Sidebar navigation
st.sidebar.title("Navigation")

menu = st.sidebar.radio(
    "Select an option",
    ["Dashboard", "Create Event", "Upcoming Events", "AI Assistant"]
)

# Store events
if "events" not in st.session_state:
    st.session_state.events = []

# Dashboard
if menu == "Dashboard":

    st.header("Welcome to AI Event Manager!")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Events", len(st.session_state.events))
    col2.metric("Upcoming Events", len(st.session_state.events))
    col3.metric("Conflicts", 0)

    st.subheader("Your Calendar")

    if st.session_state.events:
        st.dataframe(st.session_state.events)
    else:
        st.info("No events scheduled yet.")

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

            if not title:
                st.warning("Please enter an event title.")

            elif start_time >= end_time:
                st.error("End time must be after start time.")

            else:

                event = {
                    "Title": title,
                    "Date": str(event_date),
                    "Start": str(start_time),
                    "End": str(end_time),
                    "Description": description
                }

                st.session_state.events.append(event)

                st.success("Event created successfully!")

# Upcoming Events
elif menu == "Upcoming Events":

    st.header("📋 Upcoming Events")

    if st.session_state.events:
        st.dataframe(st.session_state.events)
    else:
        st.info("No upcoming events.")

# AI Assistant
elif menu == "AI Assistant":

    st.header("🤖 AI Scheduling Assistant")
    st.write("Tell me what event you want to schedule.")

    if "pending_ai_event" not in st.session_state:
        st.session_state.pending_ai_event = None

    if "ai_event_to_add" not in st.session_state:
        st.session_state.ai_event_to_add = None

    if "ai_followup" not in st.session_state:
        st.session_state.ai_followup = ""

    if st.session_state.ai_followup:
        st.info(st.session_state.ai_followup)

    message = st.text_input(
        "Enter your request",
        placeholder="Schedule a meeting tomorrow at 3 PM"
    )

    if st.button("Send"):

        if message.strip():

            try:
                event = process_request(
                    message,
                    st.session_state.pending_ai_event
                )

                if event["status"] == "incomplete":

                    st.session_state.pending_ai_event = event
                    st.session_state.ai_followup = get_followup_question(event)
                    st.warning(st.session_state.ai_followup)

                else:

                    st.session_state.pending_ai_event = None
                    st.session_state.ai_followup = ""
                    st.session_state.ai_event_to_add = event

                    st.success("Event details understood!")
                    st.json(event)

            except Exception as e:
                st.error(f"Error: {e}")

        else:
            st.warning("Please enter your request.")

    if st.session_state.ai_event_to_add:

        if st.button("Add Event to Upcoming Events"):

            event = st.session_state.ai_event_to_add

            st.session_state.events.append({
                "Title": event["title"],
                "Date": event["date"],
                "Start": event["start_time"],
                "End": event["end_time"],
                "Description": event.get("description", "")
            })

            st.session_state.ai_event_to_add = None

            st.success("Event added successfully!")
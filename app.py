import streamlit as st
from datetime import date, time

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

    message = st.text_input(
        "Enter your request",
        placeholder="Schedule an AI meeting tomorrow at 3 PM"
    )

    if st.button("Send"):

        if message:
            st.info("Your request: " + message)
            st.warning(
                "AI integration will be connected with Member 1's agent."
            )
        else:
            st.warning("Please enter your request.")
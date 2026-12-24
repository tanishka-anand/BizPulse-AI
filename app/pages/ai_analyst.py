import streamlit as st

from app.chatbot import run_chatbot

from app.shared.components import render_page_header


def render_ai_analyst_page():
    render_page_header(
        "AI Business Analyst",
        "Ask questions about business performance, products, sales, stores, "
        "categories and inventory.",
    )

    st.caption(
        "The chatbot analyses the complete dataset, "
        "independent of dashboard filters."
    )

    # --------------------------------------------------
    # SESSION STATE
    # --------------------------------------------------

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    if "pending_chat_prompt" not in st.session_state:
        st.session_state.pending_chat_prompt = None

    # --------------------------------------------------
    # CHAT CONTROLS
    # --------------------------------------------------

    control_col1, control_col2 = st.columns([4, 1])

    with control_col2:
        if st.button(
            "Clear Conversation",
            use_container_width=True,
            key="clear_chat_conversation",
        ):
            st.session_state.chat_history = []
            st.session_state.pending_chat_prompt = None
            st.rerun()

    st.divider()

    # --------------------------------------------------
    # EXAMPLE QUESTIONS
    # --------------------------------------------------

    if not st.session_state.chat_history:

        st.info(
            "Welcome to BizPulse AI Analyst. "
            "Ask a question about your business data to get started."
        )

        st.markdown("**Try asking:**")

        example_questions = [
            "What is the total business revenue?",
            "Which products generate the highest revenue?",
            "Which stores perform best?",
            "What are the main inventory risks?",
            "Show me the monthly revenue trend.",
        ]

        for index in range(0, len(example_questions), 2):

            question_cols = st.columns(2)

            for offset, column in enumerate(question_cols):

                question_index = index + offset

                if question_index >= len(example_questions):
                    continue

                question = example_questions[question_index]

                with column:
                    if st.button(
                        question,
                        use_container_width=True,
                        key=f"example_question_{question_index}",
                    ):
                        st.session_state.pending_chat_prompt = question
                        st.rerun()

    # --------------------------------------------------
    # CONVERSATION HISTORY
    # --------------------------------------------------

    for message in st.session_state.chat_history:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # --------------------------------------------------
    # USER INPUT
    # --------------------------------------------------

    typed_prompt = st.chat_input(
        "Ask a business question..."
    )

    user_prompt = (
        typed_prompt
        or st.session_state.pending_chat_prompt
    )

    if user_prompt:

        st.session_state.pending_chat_prompt = None

        previous_history = st.session_state.chat_history.copy()

        st.session_state.chat_history.append(
            {
                "role": "user",
                "content": user_prompt,
            }
        )

        with st.chat_message("user"):
            st.markdown(user_prompt)

        with st.chat_message("assistant"):

            with st.spinner(
                "BizPulse AI is analysing your business data..."
            ):

                try:
                    ai_response = run_chatbot(
                        user_prompt,
                        conversation_history=previous_history,
                    )

                except Exception as chatbot_error:
                    ai_response = (
                        "I couldn't process your question. "
                        "Please try again.\n\n"
                        f"Error: {chatbot_error}"
                    )

            st.markdown(ai_response)

        st.session_state.chat_history.append(
            {
                "role": "assistant",
                "content": ai_response,
            }
        )
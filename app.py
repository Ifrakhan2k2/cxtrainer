import streamlit as st
import pandas as pd
import backend  # Imports logic from backend.py

st.set_page_config(page_title="CXTrainer", layout="wide")

# --- CSS HACK: HIDE DEPLOY BUTTON & MENU ---
st.markdown("""
    <style>
        .stAppDeployButton {display: none;}
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
    </style>
""", unsafe_allow_html=True)
# -------------------------------------------

st.title("🛡️ CXTrainer")

# --- SIDEBAR (CONTROLS) ---
with st.sidebar:
    st.header("Controls")
    
    # 1. Upload Button
    uploaded_file = st.file_uploader("Upload Coaching Plan", type="pdf")
    
    st.divider()
    
    # 2. Reset Button
    if st.button("🔄 Reset Simulation", use_container_width=True):
        st.session_state.clear()
        st.rerun()
        
    # 3. End & Evaluate Button
    if st.button("🏁 End & Evaluate", use_container_width=True):
        if "messages" in st.session_state and len(st.session_state["messages"]) > 2:
            with st.spinner("Grading performance..."):
                # Call backend to evaluate against specific winning conditions
                result = backend.evaluate_performance(
                    st.session_state["messages"], 
                    st.session_state["persona"]["winning_condition"]
                )
                st.session_state["evaluation"] = result
        else:
            st.warning("Chat for a bit longer before evaluating!")

# --- MAIN PAGE LOGIC ---
if uploaded_file:
    # 1. GENERATE PERSONA (If not already done)
    if "persona" not in st.session_state:
        with st.spinner("Analyzing Agent Weaknesses..."):
            text = backend.extract_text_from_pdf(uploaded_file)
            st.session_state["persona"] = backend.generate_persona(text)
            st.session_state["messages"] = []
            st.success("Scenario Ready!")

    persona = st.session_state["persona"]

    # 2. SHOW SCENARIO CARD
    with st.expander("📝 Scenario Briefing", expanded=True):
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"**Context:** {persona['scenario_setup']}")
            st.write(f"**Mood:** {persona['emotional_state']}")
        with col2:
            st.write(f"**Challenge:** {persona['difficult_behavior']}")
            st.write(f"**Winning Condition:** {persona['winning_condition']}")

    # 3. INITIALIZE CHAT
    if not st.session_state["messages"]:
        # --- DYNAMIC INSTRUCTIONS ---
        sys_prompt = f"""
        ROLE: You are the CUSTOMER. The User is the Support Agent.
        
        SCENARIO: {persona['scenario_setup']}
        MOOD: {persona['emotional_state']}
        GOAL: {persona['winning_condition']}
        
        CRITICAL RULES:
        1. NEVER act as the support agent. NEVER apologize for the company's mistakes.
        2. Adopt the MOOD defined above completely. If "calm", be calm. If "frustrated", be frustrated.
        3. Do not solve the problem yourself. Make the agent do it.
        4. Keep your responses short (1-3 sentences) and conversational.
        5. If the agent asks a question, answer it from the perspective of the customer in the scenario.
        """
        st.session_state["messages"].append({"role": "system", "content": sys_prompt})
        
        # Neutral opening (Letting the persona dictate the tone later)
        st.session_state["messages"].append({"role": "assistant", "content": "Hello? I'm calling about an issue."})

    # 4. SHOW CHAT HISTORY
    st.divider()
    for msg in st.session_state["messages"]:
        if msg["role"] != "system":
            with st.chat_message(msg["role"]):
                st.write(msg["content"])

    # 5. SHOW RESULTS OR INPUT
    if "evaluation" in st.session_state:
        res = st.session_state["evaluation"]
        st.divider()
        
        # --- A. Overall Verdict ---
        if res.get("overall_passed"):
            st.success("✅ PASSED: Excellent work!")
        else:
            st.error("❌ FAILED: See breakdown below.")
        
        st.info(f"**Feedback:** {res.get('feedback', 'No feedback available.')}")

        # --- B. The Breakdown Table ---
        if "condition_breakdown" in res:
            st.subheader("📋 Grading Checklist")
            
            # Create a DataFrame from the JSON list
            df = pd.DataFrame(res["condition_breakdown"])
            
            # Color code: Green for Followed, Red for Not Followed
            def color_status(val):
                color = '#d4edda' if val == 'Followed' else '#f8d7da' 
                return f'background-color: {color}; color: black;'

            # Display the table with nice formatting
            st.dataframe(
                df.style.applymap(color_status, subset=['status']),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "condition": "Requirement",
                    "status": "Result",
                    "evidence": "Evidence from Chat"
                }
            )
            
        # Button to restart ONLY the chat (keep the PDF/Persona)
        if st.button("🔄 Try Scenario Again"):
            st.session_state["messages"] = []
            del st.session_state["evaluation"]
            st.rerun()
            
    # --- IF NO EVALUATION YET, SHOW CHAT INPUT ---
    elif user_input := st.chat_input("Type your response..."):
        # User Message
        st.session_state["messages"].append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.write(user_input)
        
        # AI Message
        with st.chat_message("assistant"):
            # Ensure backend.get_ai_response returns a stream or string appropriately
            ai_response_content = backend.get_ai_response(st.session_state["messages"])
            
            # Check if response is a generator (for streaming) or string
            if hasattr(ai_response_content, '__iter__') and not isinstance(ai_response_content, str):
                response = st.write_stream(ai_response_content)
            else:
                st.write(ai_response_content)
                response = ai_response_content
            
        st.session_state["messages"].append({"role": "assistant", "content": response})

else:
    st.info("👈 Upload a Coaching Plan to begin.")
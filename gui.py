import streamlit as st
import os
import json
import time
from app import compiled_app  # Imports your exact working LangGraph state machine

st.set_page_config(page_title="Agentic Form Filler Engine", layout="wide")

st.title("🤖 Autonomous Web Automation Agentic Framework")
st.caption("Powered by LangGraph State Machines & Groq Llama 3.3 Reasoning")

# Setup default path variables safely
PROFILE_PATH = "data/my_profile.txt"
if not os.path.exists(PROFILE_PATH):
    os.makedirs("data", exist_ok=True)
    with open(PROFILE_PATH, "w") as f:
        f.write("Full Name: Amogh Kalyanpur\nEmail Address: amogh.kalyanpur@example.com")

# Read current profile content
with open(PROFILE_PATH, "r") as f:
    current_profile_data = f.read()

# Create Layout Columns
col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("📋 Step 1: Manage Core Profile Context")
    edited_profile = st.text_area(
        "Unstructured RAG Source Document (data/my_profile.txt)", 
        value=current_profile_data, 
        height=300
    )
    
    # Save edits back safely
    if edited_profile != current_profile_data:
        with open(PROFILE_PATH, "w") as f:
            f.write(edited_profile)
            
    st.subheader("🌐 Step 2: Select Target Environment")
    target_options = {
        "TutorialsPoint Practice Form": "https://www.tutorialspoint.com/selenium/practice/selenium_automation_practice.php",
        "AutomationTesting Portal": "https://demo.automationtesting.in/Register.html",
        "OpenCart Register Checkout": "https://opencart.abstracta.us/index.php?route=account/register",
        "Minimalist Test Automation Page": "https://testautomationpractice.blogspot.com/"
    }
    selected_label = st.selectbox("Choose a pre-calibrated test sandbox URL:", list(target_options.keys()))
    target_url = target_options[selected_label]
    
    st.info(f"Target URL: `{target_url}`")
    
    # Execution trigger
    launch_agent = st.button("🚀 Launch Autonomous Agent Execution Loop", use_container_width=True)

with col2:
    st.subheader("🧠 Cognitive Pipeline Observability Monitor")
    
    if launch_agent:
        status_box = st.empty()
        rag_box = st.empty()
        map_box = st.empty()
        
        with st.status("Executing LangGraph State Loops...", expanded=True) as status:
            st.write("📦 Running Node 1: Extracting text metadata into In-Memory RAG store...")
            
            # Formulate state variable payload context
            execution_context = {
                "input_file_path": PROFILE_PATH,
                "target_url": target_url,
                "structured_rag_store": {},
                "scraped_form_fields": [],
                "final_field_mappings": {}
            }
            
            # Execute graph and retrieve updated terminal output states
            output_state = compiled_app.invoke(execution_context)
            
            st.write("🌐 Running Node 2: Extracting structural DOM elements via BeautifulSoup...")
            time.sleep(1)
            
            st.write("🧠 Running Node 3: Generating multi-strategy contextual maps using Groq...")
            time.sleep(1)
            
            st.write("🤖 Running Node 4: Actuating Selenium Driver automation loop...")
            status.update(label="Pipeline loop execution complete!", state="complete", expanded=False)
            
        st.success("🎉 Automation Sequence Complete! Check your desktop browser window.")
        
        # Render internal AI calculation details live in the UI
        with st.expander("View Structured RAG Store Context JSON", expanded=True):
            st.json(output_state.get("structured_rag_store", {}))
            
        with st.expander("View Resolved Semantic Mapping Matrix JSON", expanded=True):
            st.json(output_state.get("final_field_mappings", {}))
    else:
        st.light_sidebar_indicator = st.info("Await launch sequence initiation. Execution metrics will display here dynamically.")

    
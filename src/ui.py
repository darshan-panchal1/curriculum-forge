import streamlit as st
import requests
import json
import os

# Page Config
st.set_page_config(
    page_title="Curriculum Forge",
    page_icon="🎓",
    layout="wide"
)

# Title & Description
st.title("🎓 Inclusive Curriculum Forge")
st.markdown("""
**AI-Powered Curriculum Generator** with automated accessibility auditing and bias checking.
""")

# Sidebar Controls
with st.sidebar:
    st.header("Configuration")
    topic = st.text_input("Topic", value="Introduction to Fractions")
    standard_id = st.text_input("Standard ID (Optional)", value="3.NF.A.1")
    
    st.divider()
    
    generate_btn = st.button("🚀 Generate Curriculum", type="primary")
    
    st.info("""
    **How it works:**
    1. **Retrieves** relevant educational standards (RAG).
    2. **Drafts** an initial inclusive lesson plan.
    3. **Critiques** the draft using Axe (accessibility) and LLM (bias).
    4. **Iterates** automatically if quality checks fail.
    """)

# Main Content Area
if generate_btn:
    # 1. Show Loading State
    with st.status("🤖 AI Agents at work...", expanded=True) as status:
        st.write("🔍 Retrieving standards from Qdrant...")
        
        # API Payload
        payload = {
            "topic": topic,
            "standard_id": standard_id if standard_id.strip() else None
        }
        
        try:
            # 2. Call the API
            # Note: Ensure your FastAPI server is running on localhost:8000
            response = requests.post(
                "http://localhost:8000/api/v1/generate",
                json=payload,
                timeout=120  # Give it time to loop
            )
            
            if response.status_code == 200:
                data = response.json()
                status.update(label="✅ Generation Complete!", state="complete", expanded=False)
                
                # --- RESULTS DISPLAY ---
                
                # Columns for Layout
                col1, col2 = st.columns([1, 1])
                
                with col1:
                    st.subheader("📝 Generated Content")
                    # Render the HTML in an iframe-like box
                    st.components.v1.html(data["content"], height=600, scrolling=True)
                    
                    with st.expander("View Raw HTML"):
                        st.code(data["content"], language="html")

                with col2:
                    st.subheader("⚙️ Agent metadata")
                    
                    # Metrics
                    m1, m2, m3 = st.columns(3)
                    m1.metric("Iterations", data["iterations"])
                    m2.metric("Quality Check", "Passed" if data["quality_passed"] else "Max Iterations")
                    m3.metric("Standard", data["standard_id"])
                    
                    st.markdown("### 🧐 Critic's Final Feedback")
                    if data["critique_feedback"]:
                        st.warning(data["critique_feedback"])
                    else:
                        st.success("No critical issues found!")
                        
                    st.markdown("### 📚 Standard Alignment")
                    st.caption(data["standard_description"])

            else:
                status.update(label="❌ Error", state="error")
                st.error(f"API Error: {response.status_code}")
                st.write(response.text)
                
        except Exception as e:
            status.update(label="❌ Connection Failed", state="error")
            st.error(f"Could not connect to API: {e}")
            st.warning("Make sure the FastAPI server is running: `uvicorn src.api:app --reload`")
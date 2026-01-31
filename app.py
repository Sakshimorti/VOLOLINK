import streamlit as st
import pandas as pd
import json
import os
from datetime import datetime
from engine import get_matching_results, load_volunteers

# Page Page configuration
st.set_page_config(page_title="VolunteerLink - Admin Portal", layout="wide")

# --- Constants & Paths ---
REQUESTS_FILE = 'data/requests.json'
APPLICATIONS_FILE = 'data/applications.json'
VOLUNTEERS_FILE = 'data/volunteers.json'

# --- Utility Functions ---
def load_json(path):
    if not os.path.exists(path): return {}
    with open(path, 'r') as f:
        return json.load(f)

def save_json(path, data):
    with open(path, 'w') as f:
        json.dump(data, f, indent=2)

# --- Initialize session state ---
if 'logged_in_org' not in st.session_state:
    st.session_state.logged_in_org = None
if 'selected_req_id' not in st.session_state:
    st.session_state.selected_req_id = None
if 'matching_results' not in st.session_state:
    st.session_state.matching_results = {}

# --- LOGIN & REGISTRATION SCREEN ---
if st.session_state.logged_in_org is None:
    st.title("🚀 VolunteerLink – NGO/Admin Portal")
    
    auth_mode = st.radio("Mode", ["Login", "Register New Organization"], horizontal=True)
    
    if auth_mode == "Login":
        with st.form("login_form"):
            vols_db = load_json(VOLUNTEERS_FILE)
            org_list = vols_db.get('organizations', ["City Health Center", "Community Food Bank"])
            org_name = st.selectbox("Select Organization", org_list)
            login_btn = st.form_submit_button("Login as Organization")
            if login_btn:
                st.session_state.logged_in_org = org_name
                st.rerun()
    else:
        with st.form("register_org"):
            new_org = st.text_input("New Organization Name")
            reg_btn = st.form_submit_button("Create Organization")
            if reg_btn:
                if new_org:
                    vols_db = load_json(VOLUNTEERS_FILE)
                    if 'organizations' not in vols_db: vols_db['organizations'] = []
                    if new_org not in vols_db['organizations']:
                        vols_db['organizations'].append(new_org)
                        save_json(VOLUNTEERS_FILE, vols_db)
                        st.success(f"Organization '{new_org}' created! Now login.")
                    else:
                        st.error("Organization already exists.")
                else:
                    st.error("Please enter a name.")
else:
    # --- ADMIN DASHBOARD ---
    st.sidebar.title(f"🏢 {st.session_state.logged_in_org}")
    if st.sidebar.button("Logout"):
        st.session_state.logged_in_org = None
        st.rerun()

    # --- SIDEBAR: SELECTED CANDIDATES ---
    st.sidebar.divider()
    st.sidebar.subheader("⭐ Selected Candidates")
    apps_data = load_json(APPLICATIONS_FILE).get('applications', [])
    vols_data = load_volunteers()
    vol_dict = {v['id']: v['name'] for v in vols_data}
    
    all_reqs = load_json(REQUESTS_FILE).get('requests', [])
    org_req_ids = [r['id'] for r in all_reqs if r['organization'] == st.session_state.logged_in_org]
    
    org_matches = [a for a in apps_data if a['status'] == 'matched' and a['request_id'] in org_req_ids]
    
    if org_matches:
        for match in org_matches:
            with st.sidebar.container(border=True):
                st.write(f"**{vol_dict.get(match['volunteer_id'], 'Unknown')}**")
                st.caption(f"Task: {match['request_id']}")
    else:
        st.sidebar.info("No candidates matched yet.")

    # --- MAIN CONTENT TABS ---
    st.title("Admin Management Console")
    tab1, tab2, tab3 = st.tabs(["🆕 Create Request", "🎯 Matching & Selection", "📜 Request History"])

    # --- TAB 1: CREATE REQUEST ---
    with tab1:
        st.header("Create New Volunteer Request")
        with st.form("request_form"):
            col1, col2 = st.columns(2)
            with col1:
                task_type = st.selectbox("Task Type", ["Medical Assistance", "Logistics", "Admin", "Counseling", "Driving"])
                urgency = st.select_slider("Urgency", options=["Low", "Medium", "High"], value="High")
            with col2:
                all_skills = ["first aid", "patient care", "emergency response", "data entry", "administration", "driving", "psychological support", "logistics", "heavy lifting"]
                required_skills = st.multiselect("Required Skills", all_skills, default=["first aid"])
                location_radius = st.number_input("Max Distance (km)", min_value=1, max_value=50, value=10)
            
            submit_button = st.form_submit_button("Broadcast Request")
            
            if submit_button:
                req_id = f"R{datetime.now().strftime('%y%m%d%H%M%S')}"
                new_req = {
                    "id": req_id,
                    "organization": st.session_state.logged_in_org,
                    "task_type": task_type.lower(),
                    "required_skills": required_skills,
                    "urgency": urgency.lower(),
                    "location_km": location_radius,
                    "status": "active"
                }
                
                req_data = load_json(REQUESTS_FILE)
                req_data['requests'].append(new_req)
                save_json(REQUESTS_FILE, req_data)
                
                st.success(f"Request {req_id} broadcasted!")
                st.session_state.selected_req_id = req_id

    # --- TAB 2: MATCHING & SELECTION ---
    with tab2:
        st.header("AI Candidate Recommendation")
        my_active_reqs = [r for r in all_reqs if r['organization'] == st.session_state.logged_in_org and r['status'] == 'active']
        
        if not my_active_reqs:
            st.info("No active requests found.")
        else:
            req_options = {f"{r['id']} - {r['task_type'].title()}": r['id'] for r in my_active_reqs}
            default_ix = 0
            if st.session_state.selected_req_id in req_options.values():
                default_ix = list(req_options.values()).index(st.session_state.selected_req_id)
                
            selected_label = st.selectbox("Select Request", list(req_options.keys()), index=default_ix)
            sel_req_id = req_options[selected_label]
            st.session_state.selected_req_id = sel_req_id
            
            curr_req = next(r for r in my_active_reqs if r['id'] == sel_req_id)
            
            apps_data = load_json(APPLICATIONS_FILE).get('applications', [])
            interested_vol_ids = [a['volunteer_id'] for a in apps_data if a['request_id'] == sel_req_id and a['status'] == 'pending']
            
            all_vols = load_volunteers()
            interested_vols = [v for v in all_vols if v['id'] in interested_vol_ids]
            
            if not interested_vols:
                st.warning("No volunteers have expressed interest yet.")
            else:
                if st.button("🧠 Run AI Matcher", type="primary"):
                    with st.spinner("AI Analysis..."):
                        results = get_matching_results(curr_req, interested_vols)
                        st.session_state.matching_results[sel_req_id] = results
                
                if sel_req_id in st.session_state.matching_results:
                    for res in st.session_state.matching_results[sel_req_id]:
                        vol = next((v for v in vols_data if v['id'] == res['volunteer_id']), None)
                        if not vol: continue
                        is_matched = any(a['volunteer_id'] == vol['id'] and a['request_id'] == sel_req_id and a['status'] == 'matched' for a in apps_data)
                        
                        with st.container(border=True):
                            c1, c2, c3 = st.columns([1, 4, 1.5])
                            with c1:
                                st.metric("Score", f"{res['score']}%")
                            with c2:
                                st.markdown(f"#### {vol['name']}")
                                st.write(f"**AI Reason:** {res['explanation_org']}")
                                
                                # Highlight skills
                                st.markdown("**Known Skills:**")
                                skill_cols = st.columns(len(vol['skills']) if vol['skills'] else 1)
                                for i, skill in enumerate(vol['skills']):
                                    # Simple badge-like style
                                    st.markdown(f"<span style='background-color:#e1f5fe; padding:2px 8px; border-radius:12px; font-size:12px; color:#01579b; margin-right:5px;'>{skill}</span>", unsafe_allow_html=True)
                                
                                st.caption(f"Distance: {vol['location_km']}km | Rating: {vol['average_rating']}⭐")
                            with c3:
                                if is_matched:
                                    st.button("✅ MATCHED", disabled=True, key=f"matched_{vol['id']}_{sel_req_id}")
                                else:
                                    if st.button("🤝 Match", key=f"sel_{vol['id']}_{sel_req_id}", type="secondary", use_container_width=True):
                                        full_apps = load_json(APPLICATIONS_FILE)
                                        for a in full_apps['applications']:
                                            if a['request_id'] == sel_req_id and a['volunteer_id'] == vol['id']:
                                                a['status'] = 'matched'
                                        save_json(APPLICATIONS_FILE, full_apps)
                                        st.rerun()

    # --- TAB 3: HISTORY ---
    with tab3:
        st.header("Past Requests")
        my_reqs = [r for r in all_reqs if r['organization'] == st.session_state.logged_in_org]
        if my_reqs:
            st.dataframe(pd.DataFrame(my_reqs)[['id', 'task_type', 'urgency', 'status']], use_container_width=True)
        else:
            st.write("No history.")

# Sidebar Info
st.sidebar.divider()
# st.sidebar.info("💡 Open portal at Port 8502 for volunteer side.") # REMOVED AS REQUESTED

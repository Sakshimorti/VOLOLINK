import streamlit as st
import json
import os
from datetime import datetime
import uuid

# Page Configuration
st.set_page_config(page_title="VolunteerLink - Volunteer Portal", layout="centered")

# --- Constants & Paths ---
VOLUNTEERS_FILE = 'data/volunteers.json'
REQUESTS_FILE = 'data/requests.json'
APPLICATIONS_FILE = 'data/applications.json'

# --- Utility Functions ---
def load_json(path):
    if not os.path.exists(path): return {}
    with open(path, 'r') as f:
        return json.load(f)

def save_json(path, data):
    with open(path, 'w') as f:
        json.dump(data, f, indent=2)

# --- State Management ---
if 'logged_in_user' not in st.session_state:
    st.session_state.logged_in_user = None

# --- UI Components ---
st.title("🤝 Volunteer Portal")

if st.session_state.logged_in_user is None:
    st.header("Get Started")
    auth_mode = st.radio("Mode", ["Login", "Register as Volunteer"], horizontal=True)
    
    vol_db = load_json(VOLUNTEERS_FILE)
    volunteers_data = vol_db.get('volunteers', [])
    
    if auth_mode == "Login":
        names = [v['name'] for v in volunteers_data]
        login_name = st.selectbox("Login by name", [""] + names)
        if st.button("Login"):
            if login_name:
                user = next((v for v in volunteers_data if v['name'] == login_name), None)
                if user:
                    st.session_state.logged_in_user = user
                    st.rerun()
                else:
                    st.error("User not found.")
    else:
        with st.form("register_vol"):
            new_name = st.text_input("Your Name")
            all_skills = ["first aid", "patient care", "emergency response", "data entry", "administration", "driving", "psychological support", "logistics", "heavy lifting"]
            new_skills = st.multiselect("Your Skills", all_skills)
            new_dist = st.number_input("Max Radius (km)", value=5)
            reg_btn = st.form_submit_button("Create Profile")
            
            if reg_btn:
                if new_name:
                    new_vol = {
                        "id": f"V{str(uuid.uuid4())[:8]}",
                        "name": new_name,
                        "skills": new_skills,
                        "location_km": float(new_dist),
                        "availability": "today",
                        "past_tasks_completed": 0,
                        "average_rating": 5.0,
                        "reliability_score": 1.0,
                        "resume_path": "",
                        "history": []
                    }
                    vol_db['volunteers'].append(new_vol)
                    save_json(VOLUNTEERS_FILE, vol_db)
                    st.success("Profile created! You can now login.")
                else:
                    st.error("Name is required.")
else:
    # --- Main Dashboard ---
    user = st.session_state.logged_in_user
    st.sidebar.title(f"Hello, {user['name']}!")
    if st.sidebar.button("Logout"):
        st.session_state.logged_in_user = None
        st.rerun()
        
    # --- Check for Match Notifications ---
    apps_data = load_json(APPLICATIONS_FILE).get('applications', [])
    matched_apps = [a for a in apps_data if a['volunteer_id'] == user['id'] and a['status'] == 'matched']
    
    if matched_apps:
        requests_data = load_json(REQUESTS_FILE).get('requests', [])
        req_dict = {r['id']: r for r in requests_data}
        
        for match in matched_apps:
            req = req_dict.get(match['request_id'])
            if req:
                st.success(f"🎉 **Match Found!** You have been selected for: **{req['task_type'].title()}** by **{req['organization']}**.")
                st.balloons()
    
    menu = st.tabs(["📊 Impact", "👤 Profile", "🕐 History", "🔍 Opportunities"])
    
    with menu[0]:
        st.header("Your Impact")
        c1, c2 = st.columns(2)
        c1.metric("Tasks Done", user['past_tasks_completed'])
        c2.metric("Reliability", f"{int(user['reliability_score'] * 100)}%")
        
        if matched_apps:
            st.info(f"You have been successfully matched for **{len(matched_apps)}** active task(s).")

    with menu[1]:
        st.header("Profile")
        all_skills = ["first aid", "patient care", "emergency response", "data entry", "administration", "driving", "psychological support", "logistics", "heavy lifting"]
        updated_skills = st.multiselect("Update Skills", all_skills, default=user['skills'])
        if st.button("Save Changes"):
            db = load_json(VOLUNTEERS_FILE)
            for v in db['volunteers']:
                if v['id'] == user['id']:
                    v['skills'] = updated_skills
                    st.session_state.logged_in_user = v
            save_json(VOLUNTEERS_FILE, db)
            st.success("Saved!")

    with menu[2]:
        st.header("History")
        if user.get('history'):
            for item in user['history']:
                st.markdown(f"- {item}")
        else:
            st.write("No recorded history.")

    with menu[3]:
        st.header("Open Requests")
        requests = load_json(REQUESTS_FILE).get('requests', [])
        my_app_ids = [a['request_id'] for a in apps_data if a['volunteer_id'] == user['id']]
        
        for req in requests:
            with st.container(border=True):
                st.write(f"**{req['organization']}** - {req['task_type']}")
                if req['id'] in my_app_ids:
                    app_status = next((a['status'] for a in apps_data if a['request_id'] == req['id'] and a['volunteer_id'] == user['id']), "pending")
                    st.info(f"Status: **{app_status.upper()}**")
                else:
                    if st.button("Express Interest", key=f"oi_{req['id']}"):
                        apps_db = load_json(APPLICATIONS_FILE)
                        apps_db['applications'].append({
                            "volunteer_id": user['id'],
                            "request_id": req['id'],
                            "status": "pending",
                            "applied_at": datetime.now().isoformat()
                        })
                        save_json(APPLICATIONS_FILE, apps_db)
                        st.rerun()

st.sidebar.divider()
# st.sidebar.info("💡 Open portal at Port 8502 for volunteer side.") # REMOVED AS REQUESTED

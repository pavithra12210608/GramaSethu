import os
import requests
import streamlit as st

API=os.getenv("API_URL","http://localhost:8000")
LANGUAGES={"తెలుగు":"te","English":"en","हिन्दी":"hi","தமிழ்":"ta","ಕನ್ನಡ":"kn","বাংলা":"bn","ગુજરાતી":"gu","मराठी":"mr","മലയാളം":"ml","ଓଡ଼ିଆ":"or","ਪੰਜਾਬੀ":"pa","اردو":"ur","অসমীয়া":"as","बड़ो":"brx","डोगरी":"doi","कॉशुर":"ks","कोंकणी":"kok","मैथिली":"mai","মৈতৈলোন্":"mni","नेपाली":"ne","संस्कृतम्":"sa","सাঁওতালি":"sat","سنڌي":"sd","Manipuri":"mni"}
st.set_page_config(page_title="GramaSethu",page_icon="💧",layout="wide")
st.markdown("""<style>
.stApp{background:#f4f8f5;color:#17352b}.block-container{max-width:1100px;padding-top:2rem}
[data-testid="stMetric"]{background:white;padding:16px;border-radius:14px;border:1px solid #dce9e1}
div.stButton>button{border-radius:12px;min-height:44px;font-weight:650}
</style>""",unsafe_allow_html=True)
st.title("💧 GramaSethu")
st.caption("మీ గొంతు · మీ గ్రామం · మీ పరిష్కారం  |  Your Voice, Your Village, Your Solution")
language_name=st.selectbox("మీ భాష / Your language",list(LANGUAGES))
lang=LANGUAGES[language_name]
mode=st.sidebar.radio("Open",["Report a water problem","Check complaint status","Official dashboard"])

def post(path,data,headers=None):
    return requests.post(API+path,json=data,headers=headers,timeout=15)
def get(path,headers=None):
    return requests.get(API+path,headers=headers,timeout=15)

if mode=="Report a water problem":
    st.header("Report a broken hand pump")
    st.markdown("### 🎙️ Tell us what happened")
    st.info("You can record and replay audio here, but speech recognition and spoken replies are not configured. Please type your words below. Telugu and English are prioritized for future provider integration.")
    recording=st.audio_input("Record your complaint in your language")
    if recording:
        st.audio(recording)
        try:
            spoken=requests.post(API+"/speech/transcribe",data={"language":lang},files={"audio":(recording.name,recording.getvalue(),recording.type or "audio/wav")},timeout=30).json()
            st.warning(spoken.get("message","Audio transcription provider is not configured."))
        except requests.RequestException as e: st.error(f"Could not send recording: {e}")
    transcript=st.text_area("What happened? / ఏమి జరిగింది?",placeholder="Our village hand pump near the school has not been working since yesterday.",height=120)
    location=st.text_input("Where is the hand pump? / పంపు ఎక్కడ ఉంది?",placeholder="Near the village school")
    duration=st.text_input("How long has it been broken? / ఎంతకాలంగా?",placeholder="Since yesterday")
    village_id=st.number_input("Demo village ID",min_value=1,value=1,help="Seed data uses village ID 1")
    if st.button("Review my complaint",type="primary",use_container_width=True):
        if not transcript.strip() or not location.strip(): st.error("Please describe the problem and its location.")
        else:
            st.session_state.preview={"village_id":int(village_id),"language":lang,"transcript":transcript,"location":location,"duration":duration or "Not specified","confirmed":False}
            try: st.session_state.extracted=post("/complaints/preview",st.session_state.preview).json()["data"]
            except requests.RequestException as e: st.error(f"API unavailable: {e}")
    if st.session_state.get("extracted"):
        d=st.session_state.extracted
        st.subheader("Please check these details")
        st.write(f"**Issue:** {d['issue_type']} · **Location:** {d['location']} · **Duration:** {d['duration']} · **Priority:** {d['priority']}")
        st.write(f"**Your words:** {d['description']}")
        a,b=st.columns(2)
        if a.button("Confirm and register",type="primary",use_container_width=True):
            payload={**st.session_state.preview,"confirmed":True}
            try:
                r=post("/complaints",payload)
                if r.ok:
                    data=r.json();st.success(f"Complaint registered: **{data['complaint_id']}**. The demonstration authority acknowledged it.")
                    st.session_state.last_id=data["complaint_id"];st.session_state.pop("extracted",None)
                else: st.error(r.text)
            except requests.RequestException as e: st.error(f"API unavailable: {e}")
        if b.button("Edit details",use_container_width=True): st.session_state.pop("extracted",None)
elif mode=="Check complaint status":
    st.header("Check your complaint")
    complaint_id=st.text_input("Complaint ID",value=st.session_state.get("last_id",""),placeholder="GS-1A2B3C4D")
    if st.button("Check status",type="primary") and complaint_id:
        try:
            r=get("/complaints/"+complaint_id.strip())
            if r.ok:
                c=r.json();st.success(f"**{c['complaint_id']}** · {c['status'].replace('_',' ').title()}")
                st.write(f"{c['issue_type']} at {c['location']} · {c['village']}")
            else: st.error("Complaint not found. Please check the ID.")
        except requests.RequestException as e: st.error(f"API unavailable: {e}")
    st.caption("Status is retrieved from the complaint database. Speech status queries need a configured speech provider.")
else:
    st.header("Official dashboard")
    st.info("Sign in with a seeded demonstration official account. Never use these demo credentials in production.")
    username=st.text_input("Username");password=st.text_input("Password",type="password")
    if st.button("Sign in"):
        try:
            r=requests.post(API+"/auth/token",data={"username":username,"password":password},timeout=15)
            if r.ok: st.session_state.token=r.json()["access_token"]
            else: st.error("Sign in failed")
        except requests.RequestException as e: st.error(f"API unavailable: {e}")
    if st.session_state.get("token"):
        headers={"Authorization":"Bearer "+st.session_state.token}
        try:
            r=get("/officials/summary",headers)
            if r.ok:
                d=r.json(); cols=st.columns(4)
                for col,k in zip(cols,["total","pending","escalated","resolved"]): col.metric(k.title(),d[k])
                for c in d["complaints"]:
                    with st.expander(f"{c['complaint_id']} · {c['issue_type']} · {c['status']}"):
                        st.write(f"{c['village']} — {c['location']} · {c['priority']} priority")
                        tech=st.text_input("Assign technician",key="tech"+c["complaint_id"])
                        if st.button("Assign",key="assign"+c["complaint_id"]) and tech:
                            rr=requests.post(API+f"/complaints/{c['complaint_id']}/assign",params={"technician":tech},headers=headers,timeout=15);st.write(rr.json())
                        status=st.selectbox("Update status",["in_progress","resolved","verified","escalated"],key="status"+c["complaint_id"])
                        if st.button("Update",key="update"+c["complaint_id"]):
                            rr=requests.patch(API+f"/complaints/{c['complaint_id']}/status",params={"status":status},headers=headers,timeout=15);st.write(rr.json())
            else: st.error("This account cannot open the official dashboard.")
        except requests.RequestException as e: st.error(f"API unavailable: {e}")

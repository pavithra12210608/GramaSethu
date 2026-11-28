import os
import requests
import streamlit as st
from frontend.response_feedback import show_api_result
from frontend.style import STATUS_LABELS, STATUS_MESSAGES, apply_styles

API=os.getenv("API_URL","http://localhost:8000")
LANGUAGES={"తెలుగు":"te","English":"en","हिन्दी":"hi","தமிழ்":"ta","ಕನ್ನಡ":"kn","বাংলা":"bn","ગુજરાતી":"gu","मराठी":"mr","മലയാളം":"ml","ଓଡ଼ିଆ":"or","ਪੰਜਾਬੀ":"pa","اردو":"ur","অসমীয়া":"as","बड़ो":"brx","डोगरी":"doi","कॉशुर":"ks","कोंकणी":"kok","मैथिली":"mai","মৈতৈলোন্":"mni","नेपाली":"ne","संस्कृतम्":"sa","सাঁওতালি":"sat","سنڌي":"sd","Manipuri":"mni"}
st.set_page_config(page_title="GramaSethu",page_icon="💧",layout="wide")
apply_styles()
st.title("💧 GramaSethu")
st.markdown("మీ గొంతు · మీ గ్రామం · మీ పరిష్కారం  |  **Your Voice, Your Village, Your Solution**")
st.info("Demonstration service · Mock authority only · No real government complaint is filed")
language_name=st.selectbox("మీ భాష / Your language",list(LANGUAGES))
lang=LANGUAGES[language_name]
st.sidebar.markdown("### GramaSethu services")
mode=st.sidebar.radio("Choose a service",["Report a water problem","Check complaint status","Official dashboard","Technician workspace"])

def post(path,data,headers=None):
    return requests.post(API+path,json=data,headers=headers,timeout=15)
def get(path,headers=None):
    return requests.get(API+path,headers=headers,timeout=15)

if mode=="Report a water problem":
    st.header("Report a water problem")
    st.markdown("Share a few details so the right team can help.")
    st.markdown("### 1. Tell us what happened")
    st.caption("Describe the water problem in your own words. You may type or record it.")
    st.info("Audio transcription is not available in this demo. You can still record and enter the details below.")
    recording=st.audio_input("Record your complaint in your language")
    if recording:
        st.audio(recording)
        try:
            spoken=requests.post(API+"/speech/transcribe",data={"language":lang},files={"audio":(recording.name,recording.getvalue(),recording.type or "audio/wav")},timeout=30).json()
            st.warning(spoken.get("message","Audio transcription provider is not configured."))
        except requests.RequestException as e: st.error(f"Could not send recording: {e}")
    transcript=st.text_area("What happened? / ఏమి జరిగింది?",placeholder="Our village hand pump near the school has not been working since yesterday.",height=120)
    st.markdown("### 2. Where is the problem?")
    location=st.text_input("Location / పంపు ఎక్కడ ఉంది?",placeholder="For example, near the village school")
    st.markdown("### 3. How long has this been happening?")
    duration=st.text_input("Duration / ఎంతకాలంగా?",placeholder="For example, since yesterday")
    st.markdown("### 4. Village")
    village_id=st.number_input("Village demo selection",min_value=1,value=1,help="This demonstration currently uses village 1")
    st.markdown("### 5. Review your complaint")
    st.caption("We’ll show you the details before you register the complaint.")
    if st.button("Review my complaint",type="primary",use_container_width=True):
        if not transcript.strip(): st.error("Please describe the problem.")
        else:
            st.session_state.preview={"village_id":int(village_id),"language":lang,"transcript":transcript,"location":location,"duration":duration or "Not specified","confirmed":False}
            try:
                result=post("/complaints/preview",st.session_state.preview).json()
                st.session_state.extracted=result["data"];st.session_state.workflow_state=result["state"];st.session_state.workflow_missing=result["missing"];st.session_state.workflow_question=result["question"]
            except requests.RequestException as e: st.error(f"API unavailable: {e}")
    if st.session_state.get("extracted"):
        d=st.session_state.extracted
        st.subheader("Please check your complaint details")
        with st.container(border=True):
            st.write(f"**Issue**  \n{d['issue_type']}")
            st.write(f"**Village**  \n{d.get('village','')}")
            st.write(f"**Location**  \n{d['location'] or 'Not provided'}")
            st.write(f"**How long**  \n{d['duration']}")
            st.write(f"**Priority**  \n{d['priority']}")
        st.write(f"**Your words:** {d['description']}")
        if st.session_state.workflow_state!="READY_FOR_CONFIRMATION":
            st.info(st.session_state.workflow_question)
            answer=st.text_input("Your answer")
            if st.button("Continue",key="workflow_continue") and answer.strip():
                missing=st.session_state.workflow_missing
                field=missing[0]
                prior=st.session_state.preview
                turn={**prior,"answer":answer,"answer_for":field}
                rr=post("/complaints/workflow/turn",turn)
                if rr.ok:
                    result=rr.json();st.session_state.extracted=result["extracted"];st.session_state.workflow_state=result["state"];st.session_state.workflow_missing=result["missing"];st.session_state.workflow_question=result["question"]
                    st.session_state.preview.update({"transcript":result["transcript"],"location":result["location"],"duration":result["duration"] or "Not specified"})
                    st.rerun()
                else: st.error(rr.text)
        else:
            st.success("All required details are ready. Review and confirm to register.")
        a,b=st.columns(2)
        if st.session_state.workflow_state=="READY_FOR_CONFIRMATION" and a.button("Confirm and register",type="primary",use_container_width=True):
            payload={**st.session_state.preview,"confirmed":True}
            try:
                r=post("/complaints/workflow/confirm",payload)
                if r.ok:
                    data=r.json();ack=data.get("authority") or {};st.success(f"Complaint registered: **{data['complaint_id']}**. Mock authority acknowledgement: **{ack.get('reference_id','pending')}**.")
                    st.session_state.last_id=data["complaint_id"];st.session_state.pop("extracted",None);st.session_state.pop("workflow_state",None)
                else: st.error(r.text)
            except requests.RequestException as e: st.error(f"API unavailable: {e}")
        if b.button("Edit details",use_container_width=True): st.session_state.pop("extracted",None);st.session_state.pop("workflow_state",None)
elif mode=="Check complaint status":
    st.header("Check your complaint")
    complaint_id=st.text_input("Complaint ID",value=st.session_state.get("last_id",""),placeholder="GS-1A2B3C4D")
    if st.button("Check status",type="primary") and complaint_id:
        try:
            r=get("/complaints/"+complaint_id.strip())
            if r.ok:
                c=r.json()
                with st.container(border=True):
                    st.subheader("Complaint status")
                    st.markdown(f"**Complaint ID**  \n`{c['complaint_id']}`")
                    st.markdown(f"**Current status:** {STATUS_LABELS.get(c['status'], c['status'].replace('_',' ').title())}")
                    st.info(STATUS_MESSAGES.get(c['status'], "Your complaint status has been updated."))
                    st.write(f"**Issue:** {c['issue_type']}")
                    st.write(f"**Location:** {c['location']} · {c['village']}")
                    st.caption(f"Latest update: {STATUS_LABELS.get(c['status'], c['status'].replace('_',' ').title())}")
                if c.get("resolution"):
                    st.markdown("### Resolution notes")
                    st.write(c["resolution"]["notes"] or "No additional notes provided.")
                    st.caption("Work has been verified." if c["resolution"]["verified"] else "Work is awaiting verification.")
            else: st.error("Complaint not found. Please check the ID.")
        except requests.RequestException as e: st.error(f"API unavailable: {e}")
    st.caption("Enter the complaint ID you received after registration to see its latest update.")
elif mode=="Official dashboard":
    st.header("Official dashboard")
    st.info("Sign in with a seeded demonstration official account. Never use these demo credentials in production.")
    username=st.text_input("Username");password=st.text_input("Password",type="password")
    if st.button("Sign in"):
        try:
            r=requests.post(API+"/auth/token",data={"username":username,"password":password},timeout=15)
            if r.ok: st.session_state.token=r.json()["access_token"];st.session_state.official_role=r.json()["role"]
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
                    status_label=STATUS_LABELS.get(c["status"],c["status"].replace("_"," ").title())
                    with st.expander(f"{c['issue_type']} · {status_label}"):
                        st.markdown(f"**Complaint ID**  \n`{c['complaint_id']}`")
                        st.markdown(f"**Status:** {status_label}")
                        st.write(f"{c['village']} — {c['location']} · {c['priority']} priority")
                        if st.session_state.official_role=="district_official" and c["status"]=="work_completed":
                            er=get(f"/complaints/{c['complaint_id']}/evidence",headers)
                            if er.ok:
                                for ev in er.json():
                                    st.write(ev["description"] or ev["filename"] or "Resolution evidence")
                                    if ev["content_type"]:
                                        media=requests.get(API+f"/complaints/{c['complaint_id']}/evidence/{ev['id']}/file",headers=headers,timeout=15)
                                        if media.ok and ev["content_type"].startswith("image/"): st.image(media.content,caption=ev["filename"])
                                        elif media.ok and ev["content_type"].startswith("audio/"): st.audio(media.content,format=ev["content_type"])
                                if any(ev["content_type"] for ev in er.json()) and st.button("Verify and close",key="verify"+c["complaint_id"]):
                                    response=requests.patch(API+f"/complaints/{c['complaint_id']}/status",params={"status":"verified","comment":"Evidence reviewed by district official"},headers=headers,timeout=15)
                                    show_api_result(response,"Resolution verified","Could not verify resolution")
                            else: st.error(er.text)
                        elif st.session_state.official_role=="coordinator" and c["status"] in ("received","acknowledged","escalated","reopened"):
                            tech=st.text_input("Technician username",value="technician",key="tech"+c["complaint_id"])
                            if st.button("Assign technician",key="assign"+c["complaint_id"]):
                                response=requests.post(API+f"/complaints/{c['complaint_id']}/assign",params={"technician":tech},headers=headers,timeout=15)
                                show_api_result(response,"Assigned","Could not assign technician")
            else: st.error("This account cannot open the official dashboard.")
        except requests.RequestException as e: st.error(f"API unavailable: {e}")
else:
    st.header("Technician workspace")
    st.info("Sign in with the seeded technician account to see assigned work.")
    username=st.text_input("Technician username",value="technician",key="technician_user");password=st.text_input("Password",type="password",key="technician_password")
    if st.button("Sign in",key="technician_login"):
        r=requests.post(API+"/auth/token",data={"username":username,"password":password},timeout=15)
        if r.ok: st.session_state.technician_token=r.json()["access_token"]
        else: st.error("Sign in failed")
    if st.session_state.get("technician_token"):
        headers={"Authorization":"Bearer "+st.session_state.technician_token}
        r=get("/complaints",headers)
        if r.ok:
            for c in r.json():
                status_label=STATUS_LABELS.get(c["status"],c["status"].replace("_"," ").title())
                with st.expander(f"{c['issue_type']} · {status_label}"):
                    st.markdown(f"**Complaint ID**  \n`{c['complaint_id']}`")
                    st.markdown(f"**Current status:** {status_label}")
                    st.write(f"**Village:** {c['village']} · **Location:** {c['location']}")
                    st.markdown("### Complaint details")
                    st.write(c['transcript'])
                    next_actions={"assigned":["accepted","rejected"],"accepted":["in_progress","rejected"],"in_progress":["work_completed"],"reopened":["in_progress"]}.get(c["status"],[])
                    if next_actions:
                        status=st.selectbox("Next action",next_actions,key="techstate"+c["complaint_id"])
                        st.markdown("### Update work")
                        st.caption("Choose the next step and add a short note about the work.")
                        comment=st.text_area("Work note / reason",key="technote"+c["complaint_id"],height=90)
                        if st.button("Update work",key="techupdate"+c["complaint_id"]):
                            try:
                                response=requests.patch(API+f"/complaints/{c['complaint_id']}/status",params={"status":status,"comment":comment},headers=headers,timeout=15)
                                show_api_result(response,"Work status updated","Could not update work")
                            except requests.RequestException as exc:
                                st.error(f"Could not update work: API request failed: {exc}")
                    else: st.caption("No technician action is available in this state.")
                    st.markdown("### Upload evidence")
                    st.caption("Add a photo or audio recording (JPG, PNG, WEBP, WAV, MP3 or OGG).")
                    uploaded=st.file_uploader("Photo or audio evidence",type=["jpg","jpeg","png","webp","wav","mp3","ogg"],key="evidence"+c["complaint_id"])
                    if uploaded and st.button("Upload evidence",key="upload"+c["complaint_id"]):
                        response=requests.post(API+f"/complaints/{c['complaint_id']}/evidence",headers=headers,data={"description":"Technician evidence"},files={"file":(uploaded.name,uploaded.getvalue(),uploaded.type)},timeout=30)
                        show_api_result(response,"Evidence uploaded","Could not upload evidence")
        else: st.error(r.text)

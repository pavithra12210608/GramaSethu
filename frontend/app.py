import os
import requests
import streamlit as st
from frontend.response_feedback import show_api_result
from frontend.style import STATUS_LABELS, STATUS_MESSAGES, apply_styles
from frontend.voice_input import apply_voice_event, voice_input
from frontend.complaint_submission import build_registration_payload

API=os.getenv("API_URL","http://localhost:8000")
LANGUAGES={"తెలుగు":"te","English":"en","हिन्दी":"hi","தமிழ்":"ta","ಕನ್ನಡ":"kn","বাংলা":"bn","ગુજરાતી":"gu","मराठी":"mr","മലയാളം":"ml","ଓଡ଼ିଆ":"or","ਪੰਜਾਬੀ":"pa","اردو":"ur","অসমীয়া":"as","बड़ो":"brx","डोगरी":"doi","कॉशुर":"ks","कोंकणी":"kok","मैथिली":"mai","মৈতৈলোন্":"mni","नेपाली":"ne","संस्कृतम्":"sa","सাঁওতালি":"sat","سنڌي":"sd","Manipuri":"mni"}
st.set_page_config(page_title="GramaSethu",page_icon="💧",layout="wide")
apply_styles()
st.title("💧 GramaSethu")
st.markdown("మీ గొంతు · మీ గ్రామం · మీ పరిష్కారం  |  **Your Voice, Your Village, Your Solution**")
st.info("Demonstration service · Mock authority only · No real government complaint is filed")
language_options=list(LANGUAGES)
language_name=st.selectbox("మీ భాష / Your language",language_options,index=language_options.index("English"))
lang=LANGUAGES[language_name]
st.sidebar.markdown("### GramaSethu services")
mode=st.sidebar.radio("Choose a service",["Report a water problem","Check complaint status","Official dashboard","Technician workspace"])

def post(path,data,headers=None):
    return requests.post(API+path,json=data,headers=headers,timeout=15)
def get(path,headers=None):
    return requests.get(API+path,headers=headers,timeout=15)

if mode=="Report a water problem":
    st.header("Report a water problem")
    st.markdown("Report a broken hand pump in a short conversation. Speak first; type only if you prefer or need to correct the transcript.")
    st.markdown("### 1 · Speak")
    st.caption("Choose Speak your complaint and describe the water problem. English (India) is selected by default.")
    st.caption("Your browser handles speech recognition. GramaSethu receives only the transcript, not a recording. Browser recognition may depend on browser and network support.")
    st.session_state.setdefault("complaint_transcript","")
    voice_event=apply_voice_event(voice_input(lang,key="complaint_voice",button_label="🎤 Speak your complaint"),st.session_state,"complaint_voice","complaint_transcript")
    if voice_event and voice_event["status"]=="result": st.success("I heard you. Review or correct the transcript below.")
    elif voice_event and voice_event["status"] in {"error","empty"}: st.warning(voice_event.get("message","Please try speaking again or type your response."))
    transcript=st.text_area("Transcript · review or edit",key="complaint_transcript",placeholder="For example: The hand pump near the village school has been broken since last week.",height=100)
    st.markdown("### 2 · Understand")
    st.caption("We use the seeded demo village, Demo Lakshmipur. If the location or duration is unclear, GramaSethu will ask you by voice.")
    village_id=1
    location=""
    duration="Not specified"
    st.markdown("### 3 · Review and confirm")
    st.caption("Nothing is registered until you confirm the complaint summary.")
    if st.button("Review my complaint",type="primary",use_container_width=True):
        if not transcript.strip(): st.error("Please speak the problem or type a short description.")
        else:
            st.session_state.pop("complaint_draft",None)
            request_draft={"village_id":int(village_id),"language":lang,"transcript":transcript,"location":location,"duration":duration or "Not specified","confirmed":False}
            try:
                response=post("/complaints/preview",request_draft)
                if not response.ok:
                    show_api_result(response,"Complaint details understood","Could not review complaint")
                    result=None
                else: result=response.json()
                if result:
                    draft={**request_draft,**result["data"]}
                    draft.update({"village_id":request_draft["village_id"],"language":request_draft["language"],"transcript":request_draft["transcript"],"location":result["data"].get("location") or request_draft["location"],"duration":result["data"].get("duration") or request_draft["duration"],"confirmed":False})
                    st.session_state.complaint_draft=draft
                    st.session_state.workflow_state=result["state"];st.session_state.workflow_missing=result["missing"];st.session_state.workflow_question=result["question"]
            except requests.RequestException as e: st.error(f"API unavailable: {e}")
    if st.session_state.get("complaint_draft"):
        draft=st.session_state.complaint_draft
        st.subheader("Clarify" if st.session_state.workflow_state!="READY_FOR_CONFIRMATION" else "Confirm")
        st.markdown(f"**You said:** “{draft['transcript']}”")
        with st.container(border=True):
            st.write(f"**Issue**  \n{draft['issue_type']}")
            st.write(f"**Village**  \n{draft.get('village','')}")
            st.write(f"**Location**  \n{draft['location'] or 'Not provided'}")
            st.write(f"**How long**  \n{draft['duration']}")
            st.write(f"**Priority**  \n{draft['priority']}")
        st.write(f"**Your words:** {draft['description']}")
        if st.session_state.workflow_state!="READY_FOR_CONFIRMATION":
            st.info(st.session_state.workflow_question)
            field=st.session_state.workflow_missing[0]
            answer_key=f"clarification_{field}"
            if st.session_state.get("active_clarification")!=field:
                st.session_state.active_clarification=field
                st.session_state[answer_key]=""
            st.markdown("**Speak your answer, or type it below**")
            voice_event=apply_voice_event(voice_input(lang,key=f"clarification_voice_{field}",button_label="🎤 Speak your answer"),st.session_state,f"clarification_voice_{field}",answer_key)
            if voice_event and voice_event["status"]=="result": st.success("Answer captured. Review it, then continue.")
            elif voice_event and voice_event["status"] in {"error","empty"}: st.warning(voice_event.get("message","Please try speaking again or type your answer."))
            answer=st.text_input("Your answer · review or edit",key=answer_key)
            if st.button("Continue",key="workflow_continue") and answer.strip():
                missing=st.session_state.workflow_missing
                field=missing[0]
                turn={key:draft[key] for key in ("village_id","language","transcript","location","duration")}
                turn.update({"answer":answer,"answer_for":field})
                rr=post("/complaints/workflow/turn",turn)
                if rr.ok:
                    result=rr.json();draft.update(result["extracted"])
                    draft.update({"village_id":turn["village_id"],"language":turn["language"],"transcript":result["transcript"],"location":result["location"],"duration":result["duration"] or "Not specified","confirmed":False})
                    st.session_state.complaint_draft=draft
                    st.session_state.workflow_state=result["state"];st.session_state.workflow_missing=result["missing"];st.session_state.workflow_question=result["question"]
                    st.rerun()
                else: st.error(rr.text)
        else:
            st.success("All required details are ready. Review and confirm to register.")
        a,b=st.columns(2)
        if st.session_state.workflow_state=="READY_FOR_CONFIRMATION" and a.button("Confirm and register",type="primary",use_container_width=True):
            payload=build_registration_payload(draft)
            try:
                r=post("/complaints/workflow/confirm",payload)
                if r.ok:
                    data=r.json();ack=data.get("authority") or {};st.success(f"Complaint registered: **{data['complaint_id']}** · Status: **{data['status']}** · Mock acknowledgement: **{ack.get('reference_id','pending')}**.")
                    st.session_state.last_id=data["complaint_id"];st.session_state.pop("complaint_draft",None);st.session_state.pop("workflow_state",None)
                else: st.error(r.text)
            except requests.RequestException as e: st.error(f"API unavailable: {e}")
        if b.button("Edit details",use_container_width=True):
            st.session_state.pop("complaint_draft",None)
            st.session_state.pop("workflow_state",None)
            st.session_state.pop("active_clarification",None)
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

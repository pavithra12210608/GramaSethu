import unittest
from io import BytesIO
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from fastapi.testclient import TestClient
from PIL import Image
from backend.app.main import app

client=TestClient(app)

class ComplaintFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from scripts.seed_data import seed
        seed()
        cls.test_password=uuid4().hex
        from backend.app.database.session import SessionLocal
        from backend.app.models.entities import User
        from backend.app.core.security import hash_password
        with SessionLocal() as db:
            for user in db.query(User).all():
                user.password_hash=hash_password(cls.test_password)
            db.commit()

    def token(self, username):
        response=client.post("/auth/token",data={"username":username,"password":self.test_password})
        self.assertEqual(response.status_code,200,response.text)
        return {"Authorization":"Bearer "+response.json()["access_token"]}

    def report(self, location=None, transcript="Hand pump is broken", duration="Since yesterday", user=None, village_id=1):
        payload={"village_id":village_id,"language":"en","transcript":transcript+" "+uuid4().hex[:5],"location":location or "Near demo " +uuid4().hex[:8],"duration":duration,"confirmed":True}
        headers=self.token(user) if user else None
        response=client.post("/complaints",json=payload,headers=headers)
        self.assertEqual(response.status_code,200,response.text)
        return response.json()

    def png(self):
        buffer=BytesIO();Image.new("RGB",(1,1),(12,80,20)).save(buffer,format="PNG");return buffer.getvalue()

    def test_health_database_connection(self):
        result=client.get("/health")
        self.assertEqual(result.status_code,200)
        self.assertEqual(result.json()["database"],"connected")

    def test_preview_confirmation_and_complaint_roundtrip(self):
        data={"village_id":1,"language":"te","transcript":"Village hand pump near the school is broken since yesterday","location":"Near school","duration":"Since yesterday"}
        preview=client.post("/complaints/preview",json=data)
        self.assertEqual(preview.status_code,200)
        self.assertEqual(preview.json()["data"]["category"],"Water")
        self.assertEqual(client.post("/complaints",json=data).status_code,400)
        data["confirmed"]=True
        created=client.post("/complaints",json=data)
        self.assertEqual(created.status_code,200,created.text)
        fetched=client.get("/complaints/"+created.json()["complaint_id"])
        self.assertEqual(fetched.status_code,200)
        self.assertEqual(fetched.json()["status"],"acknowledged")
        self.assertTrue(fetched.json()["authority"]["is_mock"])
        self.assertTrue(fetched.json()["authority"]["reference_id"].startswith("MOCK-"))
        second={**data,"transcript":"Another report: hand pump is broken","confirmed":True}
        duplicate=client.post("/complaints",json=second).json()
        self.assertNotEqual(duplicate["complaint_id"],created.json()["complaint_id"])
        self.assertEqual(duplicate["incident_id"],created.json()["incident_id"])

    def test_assignment_repair_and_resolution_verification(self):
        location="Near clinic "+uuid4().hex[:8]
        payload={"village_id":1,"language":"en","transcript":"The hand pump is broken near the clinic","location":location,"duration":"Today","confirmed":True}
        c=client.post("/complaints",json=payload).json()
        token=client.post("/auth/token",data={"username":"coordinator","password":self.test_password}).json()["access_token"]
        headers={"Authorization":"Bearer "+token}
        assigned=client.post(f"/complaints/{c['complaint_id']}/assign",params={"technician":"technician"},headers=headers)
        self.assertEqual(assigned.status_code,200,assigned.text)
        self.assertTrue(any(n["complaint_id"]==c["complaint_id"] for n in client.get("/notifications",headers={"Authorization":"Bearer "+client.post("/auth/token",data={"username":"technician","password":self.test_password}).json()["access_token"]}).json()))
        tech_token=client.post("/auth/token",data={"username":"technician","password":self.test_password}).json()["access_token"]
        tech_headers={"Authorization":"Bearer "+tech_token}
        accepted=client.patch(f"/complaints/{c['complaint_id']}/status",params={"status":"accepted"},headers=tech_headers)
        self.assertEqual(accepted.status_code,200,accepted.text)
        uploaded=client.post(f"/complaints/{c['complaint_id']}/evidence",headers=tech_headers,files={"file":("repair.png",self.png(),"image/png")},data={"description":"Repair site photo"})
        self.assertEqual(uploaded.status_code,201,uploaded.text)
        listed=client.get(f"/complaints/{c['complaint_id']}/evidence",headers=tech_headers)
        self.assertEqual(len(listed.json()),1)
        self.assertEqual(client.get(f"/complaints/{c['complaint_id']}/evidence/{uploaded.json()['id']}/file",headers=tech_headers).status_code,200)
        for status in ("in_progress","work_completed"):
            result=client.patch(f"/complaints/{c['complaint_id']}/status",params={"status":status,"comment":"Demo repair"},headers=tech_headers)
            self.assertEqual(result.status_code,200,result.text)
            self.assertEqual(result.json()["status"],status)
        district=client.post("/auth/token",data={"username":"district","password":self.test_password}).json()["access_token"]
        result=client.patch(f"/complaints/{c['complaint_id']}/status",params={"status":"verified"},headers={"Authorization":"Bearer "+district})
        self.assertEqual(result.status_code,200,result.text)
        self.assertEqual(client.get("/complaints/"+c["complaint_id"]).json()["status"],"verified")
        final_status=client.get("/complaints/"+c["complaint_id"]).json()
        self.assertEqual(final_status["resolution"]["notes"],"Demo repair")
        self.assertTrue(final_status["resolution"]["verified"])
        next_report=client.post("/complaints",json={"village_id":1,"language":"en","transcript":"Hand pump is broken again","location":location,"duration":"Today","confirmed":True}).json()
        self.assertNotEqual(next_report["incident_id"],c["incident_id"])

    def test_complete_villager_coordinator_technician_official_workflow(self):
        from backend.app.database.session import SessionLocal
        from backend.app.models.entities import User,Role,Incident
        from backend.app.core.security import hash_password
        with SessionLocal() as db:
            role=db.query(Role).filter_by(name="villager").one()
            if not db.query(User).filter_by(username="villager2qa").first():
                db.add(User(name="QA Villager Two",username="villager2qa",password_hash=hash_password(self.test_password),role_id=role.id,village_id=1,language="en"));db.commit()
        location="Complete flow "+uuid4().hex[:8]
        turn={"village_id":1,"language":"en","transcript":"There is a water problem","location":"","duration":""}
        first=client.post("/complaints/workflow/turn",json=turn).json()
        self.assertEqual(first["state"],"NEEDS_LOCATION")
        second=client.post("/complaints/workflow/turn",json={**first,"answer_for":"location","answer":location}).json()
        third=client.post("/complaints/workflow/turn",json={**second,"answer_for":"issue","answer":"hand pump broken"}).json()
        ready=client.post("/complaints/workflow/turn",json={**third,"answer_for":"duration","answer":"since yesterday"}).json()
        self.assertEqual(ready["state"],"READY_FOR_CONFIRMATION")
        premature=client.post("/complaints/workflow/confirm",json={"village_id":1,"language":"en","transcript":ready["transcript"],"location":location,"duration":ready["duration"],"confirmed":False},headers=self.token("villager1"))
        self.assertEqual(premature.status_code,400)
        payload={"village_id":1,"language":"en","transcript":ready["transcript"],"location":location,"duration":ready["duration"],"confirmed":True}
        created=client.post("/complaints/workflow/confirm",json=payload,headers=self.token("villager1"))
        self.assertEqual(created.status_code,200,created.text);first_complaint=created.json()
        self.assertEqual(first_complaint["workflow_state"],"REGISTERED")
        self.assertTrue(first_complaint["authority"]["reference_id"].startswith("MOCK-"))
        duplicate=client.post("/complaints",json={**payload,"transcript":"Another report: hand pump broken","duration":"Today"},headers=self.token("villager2qa"))
        self.assertEqual(duplicate.status_code,200,duplicate.text)
        self.assertNotEqual(duplicate.json()["complaint_id"],first_complaint["complaint_id"])
        self.assertEqual(duplicate.json()["incident_id"],first_complaint["incident_id"])
        url=f"/complaints/{first_complaint['complaint_id']}"
        self.assertEqual(client.post(url+"/assign",params={"technician":"technician"},headers=self.token("coordinator")).status_code,200)
        technician=self.token("technician")
        for status in ("accepted","in_progress"):
            self.assertEqual(client.patch(url+"/status",params={"status":status},headers=technician).status_code,200)
        upload=client.post(url+"/evidence",headers=technician,files={"file":("repair.png",self.png(),"image/png")},data={"description":"Pump repaired and tested"})
        self.assertEqual(upload.status_code,201,upload.text)
        self.assertEqual(client.patch(url+"/status",params={"status":"work_completed","comment":"Pump repaired and tested"},headers=technician).status_code,200)
        district=self.token("district")
        review=client.get(url+"/evidence",headers=district)
        self.assertEqual(review.status_code,200)
        self.assertTrue(any(item["id"]==upload.json()["id"] for item in review.json()))
        self.assertEqual(client.get(url+f"/evidence/{upload.json()['id']}/file",headers=district).status_code,200)
        verified=client.patch(url+"/status",params={"status":"verified","comment":"Evidence reviewed; resolution confirmed"},headers=district)
        self.assertEqual(verified.status_code,200,verified.text)
        final=client.get(url,headers=self.token("villager1"))
        self.assertEqual(final.status_code,200)
        self.assertEqual(final.json()["status"],"verified")
        self.assertEqual(final.json()["resolution"]["notes"],"Pump repaired and tested")
        self.assertEqual(client.get("/complaints/"+duplicate.json()["complaint_id"],headers=self.token("villager1")).status_code,403)
        with SessionLocal() as db:
            incident=db.get(Incident,first_complaint["incident_id"])
            self.assertEqual(incident.status,"open","Shared incident must stay open while linked complaints remain unresolved")
        self.assertTrue(any(n["complaint_id"]==first_complaint["complaint_id"] for n in client.get("/notifications",headers=self.token("villager1")).json()))

    def test_role_authentication(self):
        self.assertEqual(client.get("/complaints").status_code,401)
        token=client.post("/auth/token",data={"username":"district","password":self.test_password})
        self.assertEqual(token.status_code,200,token.text)
        headers={"Authorization":"Bearer "+token.json()["access_token"]}
        self.assertEqual(client.get("/officials/summary",headers=headers).status_code,200)
        villager=client.post("/auth/token",data={"username":"villager1","password":self.test_password})
        self.assertEqual(client.get("/officials/summary",headers={"Authorization":"Bearer "+villager.json()["access_token"]}).status_code,403)

    def test_speech_fallback(self):
        result=client.post("/speech/transcribe",data={"language":"te"}).json()
        self.assertEqual(result["text"],"")
        self.assertEqual(result["provider"],"text-fallback")
        invalid=client.post("/speech/transcribe",data={"language":"en"},files={"audio":("empty.wav",b"not-a-wave","audio/wav")})
        self.assertEqual(invalid.status_code,415)
        result=client.post("/speech/synthesize",data={"language":"te","text":"Complaint received"}).json()
        self.assertFalse(result["voice_available"])
        self.assertIsNone(result["audio"])

    def test_spoken_complaint_transcript_extracts_landmark_and_duration(self):
        from backend.app.workflows.complaints import process_complaint_turn
        result=process_complaint_turn({
            "village_id":1,
            "language":"en",
            "transcript":"The hand pump near the village school has been broken since last week.",
            "location":"",
            "duration":"Not specified",
        })
        self.assertEqual(result["state"],"READY_FOR_CONFIRMATION")
        self.assertEqual(result["extracted"]["issue_type"],"Broken hand pump")
        self.assertEqual(result["extracted"]["location"],"village school")
        self.assertEqual(result["extracted"]["duration"],"since last week")

    def test_voice_followups_reach_confirmation_and_existing_registration(self):
        base={"village_id":1,"language":"en","transcript":"The hand pump is broken","location":"","duration":"Not specified"}
        first=client.post("/complaints/preview",json=base).json()
        self.assertEqual(first["state"],"NEEDS_LOCATION")
        location=client.post("/complaints/workflow/turn",json={**base,"answer_for":"location","answer":"Near the village school"}).json()
        self.assertEqual(location["state"],"NEEDS_DURATION")
        duration=client.post("/complaints/workflow/turn",json={**location,"answer_for":"duration","answer":"Since last week"}).json()
        self.assertEqual(duration["state"],"READY_FOR_CONFIRMATION")
        created=client.post("/complaints/workflow/confirm",json={
            "village_id":1,
            "language":"en",
            "transcript":duration["transcript"],
            "location":duration["location"],
            "duration":duration["duration"],
            "confirmed":True,
        })
        self.assertEqual(created.status_code,200,created.text)
        self.assertEqual(created.json()["workflow_state"],"REGISTERED")
        self.assertTrue(created.json()["complaint_id"].startswith("GS-"))
        self.assertEqual(created.json()["status"],"acknowledged")

    def test_missing_location_requires_followup_and_registration_rejects(self):
        data={"village_id":1,"language":"en","transcript":"The hand pump is broken","location":"","duration":"Not specified"}
        preview=client.post("/complaints/preview",json=data)
        self.assertEqual(preview.json()["state"],"NEEDS_LOCATION")
        self.assertIn("location",preview.json()["missing"])
        data["confirmed"]=True
        self.assertEqual(client.post("/complaints",json=data).status_code,422)

    def test_coordinator_cannot_manage_other_village(self):
        from backend.app.database.session import SessionLocal
        from backend.app.models.entities import Village
        with SessionLocal() as db:
            village= db.query(Village).filter_by(name="Other Demo Village").first()
            if not village:
                village=Village(name="Other Demo Village",district="Other District",state="Telangana");db.add(village);db.commit();db.refresh(village)
            village_id=village.id
        payload={"village_id":village_id,"language":"en","transcript":"Hand pump is broken near clinic","location":"Near clinic","duration":"Today","confirmed":True}
        c=client.post("/complaints",json=payload).json()
        token=client.post("/auth/token",data={"username":"coordinator","password":self.test_password}).json()["access_token"]
        result=client.post(f"/complaints/{c['complaint_id']}/assign",params={"technician":"technician"},headers={"Authorization":"Bearer "+token})
        self.assertEqual(result.status_code,403)

    def test_login_rejects_bad_password_and_all_roles_authenticate(self):
        self.assertEqual(client.post("/auth/token",data={"username":"coordinator","password":"wrong"}).status_code,401)
        for username in ("villager1","coordinator","technician","district"):
            self.assertIn("Authorization",self.token(username))

    def test_deterministic_extraction_and_separate_asset_issues(self):
        from backend.app.workflows.complaints import extract_complaint
        pump=extract_complaint("Urgent hand pump is broken", "by school", "since yesterday")
        pipe=extract_complaint("Water pipeline is leaking", "by school", "today")
        self.assertEqual((pump.category,pump.issue_type,pump.asset,pump.priority),("Water","Broken hand pump","Hand pump","high"))
        self.assertEqual(pipe.issue_type,"Leaking water pipeline")

    def test_location_variations_link_but_different_issues_do_not(self):
        reports=[]
        for transcript,location in (("Hand pump is broken","Near the Main School"),("Hand pump still broken","By Main School"),("Water pipe leaking","At Main School")):
            r=client.post("/complaints",json={"village_id":1,"language":"en","transcript":transcript,"location":location,"duration":"Today","confirmed":True})
            self.assertEqual(r.status_code,200,r.text);reports.append(r.json())
        self.assertEqual(reports[0]["incident_id"],reports[1]["incident_id"])
        self.assertNotEqual(reports[0]["incident_id"],reports[2]["incident_id"])

    def test_langgraph_multiturn_collects_location_issue_duration_before_confirmation(self):
        base={"village_id":1,"language":"en","transcript":"There is a water problem","location":"","duration":""}
        first=client.post("/complaints/workflow/turn",json=base).json()
        self.assertEqual(first["state"],"NEEDS_LOCATION")
        premature=client.post("/complaints/workflow/confirm",json={**base,"confirmed":True})
        self.assertEqual(premature.status_code,422)
        second=client.post("/complaints/workflow/turn",json={**base,"answer_for":"location","answer":"Near the school"}).json()
        self.assertEqual(second["state"],"NEEDS_ISSUE")
        third=client.post("/complaints/workflow/turn",json={**second,"answer_for":"issue","answer":"hand pump broken"}).json()
        self.assertEqual(third["state"],"NEEDS_DURATION")
        final=client.post("/complaints/workflow/turn",json={**third,"answer_for":"duration","answer":"since yesterday"}).json()
        self.assertEqual(final["state"],"READY_FOR_CONFIRMATION")
        created=client.post("/complaints/workflow/confirm",json={"village_id":1,"language":"en","transcript":final["transcript"],"location":final["location"],"duration":final["duration"],"confirmed":True})
        self.assertEqual(created.status_code,200,created.text)
        self.assertEqual(created.json()["status"],"acknowledged")
        self.assertEqual(created.json()["workflow_state"],"REGISTERED")

    def test_registration_rejects_unspecified_duration_and_unknown_issue(self):
        payload={"village_id":1,"language":"en","transcript":"Water problem","location":"Near clinic","duration":"Not specified","confirmed":True}
        self.assertEqual(client.post("/complaints",json=payload).status_code,422)
        payload.update({"transcript":"Water pipe is leaking","duration":"Today"})
        self.assertEqual(client.post("/complaints",json=payload).status_code,200)

    def test_villager_cannot_read_another_villagers_complaint(self):
        from backend.app.database.session import SessionLocal
        from backend.app.models.entities import User,Role
        from backend.app.core.security import hash_password
        with SessionLocal() as db:
            role=db.query(Role).filter_by(name="villager").one()
            if not db.query(User).filter_by(username="villager2qa").first():
                db.add(User(name="QA Villager Two",username="villager2qa",password_hash=hash_password(self.test_password),role_id=role.id,village_id=1,language="en"));db.commit()
        own=self.report(user="villager1")
        self.assertEqual(client.get("/complaints/"+own["complaint_id"],headers=self.token("villager2qa")).status_code,403)
        self.assertEqual(client.get("/complaints/"+own["complaint_id"],headers=self.token("villager1")).status_code,200)

    def test_technician_cannot_access_unassigned_work(self):
        from backend.app.database.session import SessionLocal
        from backend.app.models.entities import User,Role
        from backend.app.core.security import hash_password
        with SessionLocal() as db:
            role=db.query(Role).filter_by(name="technician").one()
            if not db.query(User).filter_by(username="technician2qa").first():
                db.add(User(name="QA Technician Two",username="technician2qa",password_hash=hash_password(self.test_password),role_id=role.id,village_id=1,language="en"));db.commit()
        c=self.report();url=f"/complaints/{c['complaint_id']}"
        self.assertEqual(client.post(url+"/assign",params={"technician":"technician"},headers=self.token("coordinator")).status_code,200)
        other=self.token("technician2qa")
        self.assertEqual(client.get(url,headers=other).status_code,403)
        self.assertEqual(client.get(url+"/evidence",headers=other).status_code,403)
        self.assertEqual(client.patch(url+"/status",params={"status":"accepted"},headers=other).status_code,403)

    def test_invalid_transition_and_role_operation_are_rejected(self):
        c=self.report();url=f"/complaints/{c['complaint_id']}"
        self.assertEqual(client.patch(url+"/status",params={"status":"in_progress"},headers=self.token("technician")).status_code,403)
        self.assertEqual(client.patch(url+"/status",params={"status":"in_progress"},headers=self.token("coordinator")).status_code,403)
        self.assertEqual(client.patch(url+"/status",params={"status":"in_progress"},headers=self.token("district")).status_code,403)
        client.post(url+"/assign",params={"technician":"technician"},headers=self.token("coordinator"))
        self.assertEqual(client.patch(url+"/status",params={"status":"in_progress"},headers=self.token("technician")).status_code,409)

    def test_evidence_validation_authorization_and_filename_path_safety(self):
        c=self.report();url=f"/complaints/{c['complaint_id']}"
        client.post(url+"/assign",params={"technician":"technician"},headers=self.token("coordinator"))
        tech=self.token("technician");client.patch(url+"/status",params={"status":"accepted"},headers=tech)
        bad=client.post(url+"/evidence",headers=tech,files={"file":("fake.png",b"not image","image/png")})
        self.assertEqual(bad.status_code,415)
        traversal=client.post(url+"/evidence",headers=tech,files={"file":("../../unsafe.png",self.png(),"image/png")})
        self.assertEqual(traversal.status_code,400)
        valid=client.post(url+"/evidence",headers=tech,files={"file":("repair.png",self.png(),"image/png")})
        self.assertEqual(valid.status_code,201,valid.text)
        self.assertEqual(valid.json()["filename"],"repair.png")
        self.assertEqual(client.get(url+"/evidence").status_code,401)
        self.assertEqual(client.get(url+f"/evidence/{valid.json()['id']}/file").status_code,401)

    def test_resolution_verification_requires_file_evidence(self):
        c=self.report();url=f"/complaints/{c['complaint_id']}"
        client.post(url+"/assign",params={"technician":"technician"},headers=self.token("coordinator"))
        tech=self.token("technician")
        for status in ("accepted","in_progress","work_completed"):
            self.assertEqual(client.patch(url+"/status",params={"status":status},headers=tech).status_code,200)
        self.assertEqual(client.patch(url+"/status",params={"status":"verified"},headers=self.token("district")).status_code,400)

    def test_overdue_escalation_is_idempotent_and_notifies(self):
        c=self.report(user="villager1")
        from backend.app.database.session import SessionLocal
        from backend.app.models.entities import Complaint
        with SessionLocal() as db:
            row=db.query(Complaint).filter_by(public_id=c["complaint_id"]).one();row.created_at=datetime.now(timezone.utc)-timedelta(days=10);db.commit()
        first=client.post("/complaints/escalate-overdue",headers=self.token("district"))
        self.assertGreaterEqual(first.json()["escalated"],1)
        self.assertEqual(client.post("/complaints/escalate-overdue",headers=self.token("district")).json()["escalated"],0)
        self.assertEqual(client.get("/complaints/"+c["complaint_id"]).json()["status"],"escalated")
        notices=client.get("/notifications",headers=self.token("villager1")).json()
        self.assertTrue(any(n["complaint_id"]==c["complaint_id"] and "escalated" in n["message"] for n in notices))

    def test_registration_notification_and_mock_acknowledgement_persist(self):
        c=self.report(user="villager1")
        self.assertTrue(c["authority"]["reference_id"].startswith("MOCK-"))
        notices=client.get("/notifications",headers=self.token("villager1")).json()
        self.assertTrue(any(n["complaint_id"]==c["complaint_id"] and "acknowledged" in n["message"] for n in notices))

    def test_audio_signature_validation_does_not_fabricate_transcript(self):
        bad=client.post("/speech/transcribe",data={"language":"en"},files={"audio":("note.wav",b"fake audio","audio/wav")})
        self.assertEqual(bad.status_code,415)
        audio=b"RIFF\x10\x00\x00\x00WAVEdata"
        result=client.post("/speech/transcribe",data={"language":"en"},files={"audio":("note.wav",audio,"audio/wav")})
        self.assertEqual(result.status_code,200)
        self.assertEqual(result.json()["provider"],"unconfigured")
        self.assertEqual(result.json()["text"],"")

if __name__=="__main__": unittest.main()

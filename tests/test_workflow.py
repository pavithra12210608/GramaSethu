import os
import unittest
from fastapi.testclient import TestClient
from backend.app.main import app

client=TestClient(app)

class ComplaintFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from scripts.seed_data import seed
        seed()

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
        second={**data,"transcript":"Another report: hand pump is broken","confirmed":True}
        duplicate=client.post("/complaints",json=second).json()
        self.assertNotEqual(duplicate["complaint_id"],created.json()["complaint_id"])
        self.assertEqual(duplicate["incident_id"],created.json()["incident_id"])

    def test_assignment_repair_and_resolution_verification(self):
        payload={"village_id":1,"language":"en","transcript":"The hand pump is broken near the clinic","location":"Near clinic","duration":"Today","confirmed":True}
        c=client.post("/complaints",json=payload).json()
        token=client.post("/auth/token",data={"username":"coordinator","password":os.getenv("DEMO_PASSWORD", "")}).json()["access_token"]
        headers={"Authorization":"Bearer "+token}
        assigned=client.post(f"/complaints/{c['complaint_id']}/assign",params={"technician":"Ravi Kumar"},headers=headers)
        self.assertEqual(assigned.status_code,200,assigned.text)
        for status in ("in_progress","resolved","verified"):
            result=client.patch(f"/complaints/{c['complaint_id']}/status",params={"status":status},headers=headers)
            self.assertEqual(result.status_code,200,result.text)
            self.assertEqual(result.json()["status"],status)

    def test_role_authentication(self):
        self.assertEqual(client.get("/complaints").status_code,401)
        token=client.post("/auth/token",data={"username":"district","password":os.getenv("DEMO_PASSWORD", "")})
        self.assertEqual(token.status_code,200,token.text)
        headers={"Authorization":"Bearer "+token.json()["access_token"]}
        self.assertEqual(client.get("/officials/summary",headers=headers).status_code,200)
        villager=client.post("/auth/token",data={"username":"villager1","password":os.getenv("DEMO_PASSWORD", "")})
        self.assertEqual(client.get("/officials/summary",headers={"Authorization":"Bearer "+villager.json()["access_token"]}).status_code,403)

    def test_speech_fallback(self):
        result=client.post("/speech/transcribe",data={"language":"te"}).json()
        self.assertEqual(result["text"],"")
        self.assertEqual(result["provider"],"text-fallback")

if __name__=="__main__": unittest.main()

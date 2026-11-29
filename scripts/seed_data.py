import os
import secrets
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select
from backend.app.database.session import Base,engine,SessionLocal
from backend.app.models.entities import Role,Village,User,ServiceCategory,AuthorityLevel,AuthorityRouting
from backend.app.core.security import hash_password

def seed():
    demo_password = os.getenv("DEMO_PASSWORD") or secrets.token_urlsafe(32)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        for role in ("villager","coordinator","district_official","technician"):
            if not db.scalar(select(Role).where(Role.name==role)): db.add(Role(name=role))
        db.flush()
        village=db.scalar(select(Village).where(Village.name=="Demo Lakshmipur"))
        if not village:
            village=Village(name="Demo Lakshmipur",district="Demo District",state="Telangana");db.add(village);db.flush()
        users=[("villager","Demo Villager","villager1","te"),("coordinator","Village Coordinator","coordinator","te"),("district_official","District Official","district","en"),("technician","Demo Technician","technician","te")]
        for role,name,username,language in users:
            if not db.scalar(select(User).where(User.username==username)):
                db.add(User(name=name,username=username,password_hash=hash_password(demo_password),role_id=db.scalar(select(Role).where(Role.name==role)).id,village_id=village.id if role!="district_official" else None,language=language))
        if not db.scalar(select(ServiceCategory).where(ServiceCategory.name=="Water")): db.add(ServiceCategory(name="Water"))
        for level,name in [(1,"Village Coordinator"),(2,"Block/Taluk Officer"),(3,"District Officer")]:
            if not db.scalar(select(AuthorityLevel).where(AuthorityLevel.level==level)): db.add(AuthorityLevel(level=level,name=name))
        if not db.scalar(select(AuthorityRouting).where(AuthorityRouting.category=="Water")): db.add(AuthorityRouting(category="Water",authority_name="Mock Water Department",target_level=1))
        db.commit()
if __name__=="__main__": seed(); print("Fictional demo data ready. Set DEMO_PASSWORD locally before seeding if a known login password is needed.")

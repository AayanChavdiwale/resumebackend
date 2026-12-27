import base64, hashlib, hmac, os, secrets, time
import bcrypt
from fastapi import FastAPI, Depends, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
import models
from database import SessionLocal, engine
from resume_parser import extract_text
from skill_extractor import extract_skills
from matcher import match_resume_to_jobs

SECRET = os.getenv("SECRET_KEY", secrets.token_hex(32)).encode()
app = FastAPI(title="JobMatcher")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "https://quiet-cajeta-a693a3.netlify.app").split(","),
                   allow_methods=["*"], allow_headers=["*"])
models.Base.metadata.create_all(bind=engine)

def get_db():
    with SessionLocal() as db:
        yield db

def hash_password(p):
    return bcrypt.hashpw(p.encode(), bcrypt.gensalt()).decode()

def sign(text):
    return hmac.new(SECRET, text.encode(), hashlib.sha256).hexdigest()

def make_token(username):
    body = base64.urlsafe_b64encode(f"{int(time.time()) + 86400}:{username}".encode()).decode()
    return f"{body}.{sign(body)}"

def current_user(authorization: str = Header(""), db: Session = Depends(get_db)):
    body, _, sig = authorization.removeprefix("Bearer ").partition(".")
    if body and hmac.compare_digest(sig.encode(), sign(body).encode()):
        expires, name = base64.urlsafe_b64decode(body).decode().split(":", 1)
        user = db.get(models.User, name)
        if user and int(expires) > time.time():
            return user
    raise HTTPException(401, "Please log in again.")

def admin_only(user=Depends(current_user)):
    if user.role != "ADMIN":
        raise HTTPException(403, "Admins only.")
    return user

with SessionLocal() as db:
    if not db.get(models.User, "admin"):
        db.add(models.User(username="admin", password=hash_password(os.getenv("ADMIN_PASSWORD", "admin123")), role="ADMIN"))
        db.commit()

class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=100)
    password: str = Field(min_length=1, max_length=72)

class JobDto(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=5000)
    skills: str = Field(min_length=1, max_length=1000)

@app.post("/register")
def register(r: Credentials, db: Session = Depends(get_db)):
    if len(r.password) < 6 or len(r.password.encode()) > 72:
        raise HTTPException(400, "Use a password of 6 to 72 characters.")
    db.add(models.User(username=r.username.strip(), password=hash_password(r.password), role="USER"))
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "That username is taken.")
    return {"message": "Registration successful"}

@app.post("/login")
def login(r: Credentials, db: Session = Depends(get_db)):
    user = db.get(models.User, r.username.strip())
    if not user or len(r.password.encode()) > 72 or not bcrypt.checkpw(r.password.encode(), user.password.encode()):
        raise HTTPException(401, "Wrong username or password.")
    return {"token": make_token(user.username), "username": user.username, "role": user.role}

@app.get("/users")
def users(db: Session = Depends(get_db), _=Depends(admin_only)):
    return {"data": [{"username": u.username, "role": u.role} for u in db.query(models.User)]}

@app.get("/jobs")
def jobs(db: Session = Depends(get_db)):
    return {"data": db.query(models.Job).order_by(models.Job.id.desc()).all()}

@app.post("/jobs")
def add_job(r: JobDto, db: Session = Depends(get_db), _=Depends(admin_only)):
    db.add(models.Job(**r.model_dump()))
    db.commit()
    return {"message": "Job added"}

@app.delete("/jobs/{job_id}")
def delete_job(job_id: int, db: Session = Depends(get_db), _=Depends(admin_only)):
    db.query(models.Job).filter_by(id=job_id).delete()
    db.commit()
    return {"message": "Job deleted"}

@app.get("/resumes")
def resumes(db: Session = Depends(get_db), user=Depends(current_user)):
    rows = db.query(models.Resume).filter_by(username=user.username).order_by(models.Resume.id.desc())
    return {"data": [{"id": r.id, "name": r.name} for r in rows]}

@app.post("/upload-resume")
def upload_resume(file: UploadFile = File(...), db: Session = Depends(get_db), user=Depends(current_user)):
    if not file.filename.lower().endswith(".pdf") or (file.size or 0) > 5 * 1024 * 1024:
        raise HTTPException(400, "Upload a PDF of 5 MB or less.")
    try:
        content = extract_text(file.file)
    except Exception:
        raise HTTPException(400, "That PDF could not be read.")
    if not content.strip():
        raise HTTPException(400, "No text found. Scanned PDFs are not supported.")
    db.add(models.Resume(name=file.filename[-100:], content=content[:15000], username=user.username, skills=extract_skills(content)))
    db.commit()
    return {"message": "Resume uploaded"}

@app.get("/match/{resume_id}")
def match(resume_id: int, db: Session = Depends(get_db), user=Depends(current_user)):
    resume = db.get(models.Resume, resume_id)
    if not resume or resume.username != user.username:
        raise HTTPException(404, "Resume not found.")
    # Re-read the text so resumes saved by the old extractor match correctly
    return match_resume_to_jobs(extract_skills(resume.content or ""), db.query(models.Job).all())

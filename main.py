from pathlib import Path
import os, secrets, hashlib, hmac, logging
from datetime import datetime, timedelta
import joblib
import pandas as pd
from fastapi import FastAPI, Request, Form, HTTPException, Depends
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, func
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from starlette.middleware.sessions import SessionMiddleware

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "crop_model.pkl"
if not MODEL_PATH.exists():
    raise FileNotFoundError("crop_model.pkl is missing. Put your trained model beside main.py.")
model = joblib.load(MODEL_PATH)
FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
if list(getattr(model, "feature_names_in_", FEATURES)) != FEATURES:
    raise RuntimeError("The model feature order does not match the expected seven inputs.")

DATABASE_URL = os.getenv("DATABASE_URL", "mysql+pymysql://root:pooja%4027@127.0.0.1:3306/crop_suitability")
engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=1800)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(100), nullable=False)
    phone = Column(String(20), unique=True, nullable=False, index=True)
    password_hash = Column(String(300), nullable=False)
    role = Column(String(20), nullable=False, default="farmer")
    created_at = Column(DateTime, default=datetime.utcnow)

class Prediction(Base):
    __tablename__ = "predictions"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    N = Column(Float, nullable=False); P = Column(Float, nullable=False); K = Column(Float, nullable=False)
    temperature = Column(Float, nullable=False); humidity = Column(Float, nullable=False)
    ph = Column(Float, nullable=False); rainfall = Column(Float, nullable=False)
    predicted_crop = Column(String(50), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

app = FastAPI(title="Crop Suitability Prediction", version="1.0.0")
app.add_middleware(SessionMiddleware, secret_key=os.getenv("SESSION_SECRET", "local-development-key-change-before-deployment"), same_site="lax", https_only=os.getenv("COOKIE_HTTPS", "false").lower() == "true")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")
logging.basicConfig(level=logging.INFO)

@app.on_event("startup")
def startup():
    try:
        Base.metadata.create_all(bind=engine)
        # Create the first admin only when explicit environment values are supplied.
        admin_phone, admin_password = os.getenv("ADMIN_PHONE"), os.getenv("ADMIN_PASSWORD")
        if admin_phone and admin_password:
            with SessionLocal() as db:
                if not db.query(User).filter(User.phone == admin_phone).first():
                    db.add(User(full_name=os.getenv("ADMIN_NAME", "Administrator"), phone=admin_phone,
                                password_hash=hash_password(admin_password), role="admin"))
                    db.commit()
    except Exception:
                     logging.exception("DATABASE CONNECTION FAILED")
def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310000)
    return salt.hex() + "$" + digest.hex()

def verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, digest_hex = stored.split("$", 1)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), 310000)
        return hmac.compare_digest(digest.hex(), digest_hex)
    except Exception:
        return False

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()

def current_user(request: Request, db: Session = Depends(get_db)):
    user_id = request.session.get("user_id")
    if not user_id: return None
    return db.query(User).filter(User.id == user_id).first()

def page(request: Request, name: str, **context):
    return templates.TemplateResponse(name, {"request": request, **context})

class CropInput(BaseModel):
    N: float = Field(ge=0, le=200)
    P: float = Field(ge=0, le=200)
    K: float = Field(ge=0, le=250)
    temperature: float = Field(ge=-10, le=60)
    humidity: float = Field(ge=0, le=100)
    ph: float = Field(ge=0, le=14)
    rainfall: float = Field(ge=0, le=3000)

@app.get("/", response_class=HTMLResponse)
def home(request: Request): return page(request, "index.html")

@app.get("/register", response_class=HTMLResponse)
def register_page(request: Request): return page(request, "auth.html", mode="register", error=None)

@app.post("/register")
def register(request: Request, full_name: str = Form(...), phone: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    full_name, phone = full_name.strip(), phone.strip()
    if len(full_name) < 2 or len(password) < 8:
        return page(request, "auth.html", mode="register", error="Enter your name and a password with at least 8 characters.")
    if not phone.isdigit() or not 8 <= len(phone) <= 15:
        return page(request, "auth.html", mode="register", error="Enter a valid phone number using digits only.")
    if db.query(User).filter(User.phone == phone).first():
        return page(request, "auth.html", mode="register", error="This phone number is already registered. Please sign in.")
    user = User(full_name=full_name, phone=phone, password_hash=hash_password(password), role="farmer")
    db.add(user); db.commit(); db.refresh(user)
    request.session["user_id"] = user.id
    return RedirectResponse("/dashboard", status_code=303)

@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request): return page(request, "auth.html", mode="login", error=None)

@app.post("/login")
def login(request: Request, phone: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.phone == phone.strip()).first()
    if not user or not verify_password(password, user.password_hash):
        return page(request, "auth.html", mode="login", error="Phone number or password is incorrect.")
    request.session["user_id"] = user.id
    return RedirectResponse("/admin" if user.role == "admin" else "/dashboard", status_code=303)

@app.post("/logout")
def logout(request: Request):
    request.session.clear(); return RedirectResponse("/", status_code=303)

@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, user=Depends(current_user), db: Session = Depends(get_db)):
    if not user: return RedirectResponse("/login", status_code=303)
    history = db.query(Prediction).filter(Prediction.user_id == user.id).order_by(Prediction.created_at.desc()).limit(10).all()
    return page(request, "dashboard.html", user=user, history=history, timedelta=timedelta)

@app.post("/api/predict")
def predict(data: CropInput, request: Request, user=Depends(current_user), db: Session = Depends(get_db)):
    if not user: raise HTTPException(status_code=401, detail="Please sign in to make and save a prediction.")
    values = data.model_dump()
    frame = pd.DataFrame([values], columns=FEATURES)
    crop = str(model.predict(frame)[0])
    db.add(Prediction(user_id=user.id, **values, predicted_crop=crop)); db.commit()
    probabilities = model.predict_proba(frame)[0] if hasattr(model, "predict_proba") else []
    confidence = round(float(max(probabilities)) * 100, 1) if len(probabilities) else None
    return {"predicted_crop": crop, "confidence": confidence, "message": "Prediction saved to your history."}

@app.get("/admin", response_class=HTMLResponse)
def admin(request: Request, user=Depends(current_user), db: Session = Depends(get_db)):
    if not user: return RedirectResponse("/login", status_code=303)
    if user.role != "admin": raise HTTPException(status_code=403, detail="Admin access only.")
    users = db.query(User).order_by(User.created_at.desc()).limit(100).all()
    total_predictions = db.query(func.count(Prediction.id)).scalar() or 0
    total_users = db.query(func.count(User.id)).filter(User.role == "farmer").scalar() or 0
    popular = db.query(Prediction.predicted_crop, func.count(Prediction.id).label("total")).group_by(Prediction.predicted_crop).order_by(func.count(Prediction.id).desc()).limit(8).all()
    return page(request, "admin.html", user=user, users=users, total_predictions=total_predictions, total_users=total_users, popular=popular)

@app.get("/health")
def health(): return {"status": "ok", "model_loaded": True}

# Compatibility route matching the original model API's endpoint.
@app.post("/predict")
def predict_compat(data: CropInput):
    frame = pd.DataFrame([data.model_dump()], columns=FEATURES)
    return {"predicted_crop": str(model.predict(frame)[0]), "message": "Crop predicted successfully"}

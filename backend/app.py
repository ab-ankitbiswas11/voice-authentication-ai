from fastapi import FastAPI, File, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
import os
import shutil
import random
import subprocess
import sqlite3
from datetime import datetime
from speechbrain.inference import SpeakerRecognition

# ------------------------------------------------
#  INITIAL SETUP
# ------------------------------------------------
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("voices", exist_ok=True)
os.makedirs("temp", exist_ok=True)

# Load pretrained voice model
speaker_model = SpeakerRecognition.from_hparams(
    source="speechbrain/spkrec-ecapa-voxceleb",
    savedir="pretrained_models/spkrec-ecapa-voxceleb"
)

# ------------------------------------------------
#  DATABASE SETUP (SQLite)
# ------------------------------------------------
DB_PATH = "users.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        created_at TEXT
    )''')
    conn.commit()
    conn.close()

init_db()

# ------------------------------------------------
#  HELPER FUNCTIONS
# ------------------------------------------------

WORDS = [
    "alpha", "beta", "gamma", "delta", "echo", "tiger", "shadow", "matrix",
    "river", "forest", "ocean", "light", "storm", "sky", "stone", "fire", "dream"
]

def convert_to_wav(input_path, output_path):
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-i", input_path, "-ar", "16000", "-ac", "1", output_path],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        return True
    except Exception as e:
        print("FFmpeg conversion failed:", e)
        return False

def add_user_to_db(username: str):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        c.execute("INSERT INTO users (username, created_at) VALUES (?, ?)", (username, now))
        conn.commit()
    except sqlite3.IntegrityError:
        pass  # username already exists
    conn.close()

def user_exists(username: str) -> bool:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT 1 FROM users WHERE username=?", (username,))
    exists = c.fetchone() is not None
    conn.close()
    return exists

# ------------------------------------------------
#  API ROUTES
# ------------------------------------------------
@app.get("/")
def home():
    return {"message": "🧠 Voice Authentication Backend with SQLite DB Running!"}

@app.get("/get_phrase")
def get_phrase():
    phrase = random.sample(WORDS, 3)
    return {"phrase": " ".join(phrase)}

@app.post("/register")
async def register_user(username: str = Form(...), file: UploadFile = File(...)):
    user_dir = os.path.join("voices", username)
    os.makedirs(user_dir, exist_ok=True)

    raw_path = os.path.join(user_dir, "reference.webm")
    wav_path = os.path.join(user_dir, "reference.wav")

    with open(raw_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    if not convert_to_wav(raw_path, wav_path):
        return {"message": "❌ Audio conversion failed"}

    # Store user info in database
    add_user_to_db(username)
    return {"message": f"✅ User '{username}' registered successfully!"}

@app.post("/verify")
async def verify_user(username: str = Form(...), file: UploadFile = File(...)):
    if not user_exists(username):
        return {"message": f"❌ '{username}' not found. Please register first."}

    user_dir = os.path.join("voices", username)
    ref_path = os.path.join(user_dir, "reference.wav")

    if not os.path.exists(ref_path):
        return {"message": f"❌ No reference found for '{username}'."}

    test_raw = os.path.join("temp", f"{username}_test.webm")
    test_wav = os.path.join("temp", f"{username}_test.wav")

    with open(test_raw, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    if not convert_to_wav(test_raw, test_wav):
        return {"message": "❌ Audio conversion failed"}

    score, prediction = speaker_model.verify_files(ref_path, test_wav)

    # convert tensor -> float for display
    score_value = float(score) if hasattr(score, "item") else score

    os.remove(test_raw)
    os.remove(test_wav)

    if prediction and score_value > 0.75:
        return {"message": f"✅ Verified '{username}' (Similarity: {score_value:.2f})"}
    else:
        return {"message": f"❌ Voice mismatch for '{username}' (Similarity: {score_value:.2f})"}

@app.get("/users")
def get_all_users():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT username, created_at FROM users")
    rows = c.fetchall()
    conn.close()
    return {"users": [{"username": u, "registered_on": t} for u, t in rows]}

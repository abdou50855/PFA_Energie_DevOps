from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import sqlite3
import hashlib
import time

app = FastAPI(title="Microservice Auth", description="Gestion des utilisateurs et des rôles")

DB_PATH = "utilisateurs.db"
SESSION_DURATION = 30 * 60  # 30 minutes en secondes

# --- Initialisation de la base de données ---
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password_hash TEXT,
            role TEXT
        )
    ''')
    # Créer un compte Admin par défaut si la base est vide
    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        admin_pwd = hashlib.sha256("admin123".encode()).hexdigest()
        cursor.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)", 
                       ("admin", admin_pwd, "admin"))
        user_pwd = hashlib.sha256("user123".encode()).hexdigest()
        cursor.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)", 
                       ("analyste", user_pwd, "analyste"))
    conn.commit()
    conn.close()

init_db()

# --- Modèles de données ---
class LoginRequest(BaseModel):
    username: str
    password: str

# --- Endpoints ---
@app.post("/login")
def login(request: LoginRequest):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Hachage du mot de passe fourni pour le comparer à celui de la base
    pwd_hash = hashlib.sha256(request.password.encode()).hexdigest()
    
    cursor.execute("SELECT username, role FROM users WHERE username = ? AND password_hash = ?", 
                   (request.username, pwd_hash))
    user = cursor.fetchone()
    conn.close()

    if user:
        # On calcule l'heure d'expiration (Maintenant + 30 minutes)
        expiration_time = time.time() + SESSION_DURATION
        
        # Si l'utilisateur existe, on renvoie ses infos + l'heure d'expiration
        return {
            "username": user[0], 
            "role": user[1], 
            "status": "success",
            "expires_at": expiration_time 
        }
    else:
        raise HTTPException(status_code=401, detail="Nom d'utilisateur ou mot de passe incorrect.")
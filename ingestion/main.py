from fastapi import FastAPI, UploadFile, File, HTTPException
import pandas as pd
import sqlite3
import io
from pathlib import Path

app = FastAPI(title="Microservice Ingestion", description="Service pour charger et nettoyer les données")

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "donnees_brutes.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS donnees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            zone TEXT,
            type_energie TEXT,
            consommation REAL
        )
    ''')
    conn.commit()
    conn.close()

init_db()

@app.post("/upload")
async def upload_csv(file: UploadFile = File(...)):
    try:
        contents = await file.read()
        df = pd.read_csv(io.StringIO(contents.decode('utf-8', errors='replace')))
        df = df.dropna()
        
        # Nettoyage des noms de colonnes
        df.columns = [str(c).lower().strip().replace(' ', '_') for c in df.columns]
        
        # CAS PARTICULIER : merged_daily_regional.csv
        if 'conso_elec_mw' in df.columns and 'conso_gaz_mw' in df.columns:
            df = df.rename(columns={'insee_region': 'zone'})
            df = df[['date', 'zone', 'conso_elec_mw', 'conso_gaz_mw']]
            
            df_long = pd.melt(df, id_vars=['date', 'zone'], value_vars=['conso_elec_mw', 'conso_gaz_mw'], var_name='type_energie', value_name='consommation')
            df_long['type_energie'] = df_long['type_energie'].replace({'conso_elec_mw': 'Electrique', 'conso_gaz_mw': 'Gaz'})
            df = df_long
        else:
            mapping = {
                'date': 'date', 'day': 'date',
                'zone': 'zone', 'region': 'zone', 'area': 'zone',
                'type_energie': 'type_energie', 'energy_type': 'type_energie', 'type': 'type_energie', 'energie': 'type_energie',
                'consommation': 'consommation', 'consumption': 'consommation', 'kwh': 'consommation', 'value': 'consommation'
            }
            df = df.rename(columns=mapping)
        
        colonnes_attendues = ['date', 'zone', 'type_energie', 'consommation']
        if not all(col in df.columns for col in colonnes_attendues):
            raise HTTPException(status_code=400, detail=f"Colonnes manquantes. Trouvées : {df.columns.tolist()}")

        # Nettoyage
        df['consommation'] = pd.to_numeric(df['consommation'], errors='coerce')
        df = df.dropna(subset=['consommation'])
        
        df['date'] = pd.to_datetime(df['date'], errors='coerce')
        df = df.dropna(subset=['date'])
        df['date'] = df['date'].dt.strftime('%Y-%m-%d')

        df['zone'] = df['zone'].astype(str).str.strip()
        df['type_energie'] = df['type_energie'].astype(str).str.strip()

        # --- AGRÉGATION (LIGNE MAGIQUE) ---
        # On fait la somme des consommations si on a plusieurs lignes pour le même jour/zone/type
        df = df.groupby(['date', 'zone', 'type_energie'], as_index=False)['consommation'].sum()

        conn = sqlite3.connect(DB_PATH)
        df.to_sql('donnees', conn, if_exists='append', index=False)
        conn.close()
        
        return {"message": f"Succès ! {len(df)} lignes agrégées et importées."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/data")
def get_data():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM donnees LIMIT 10")
    rows = cursor.fetchall()
    conn.close()
    if not rows:
        return {"message": "La base de données est vide."}
    return {"data": rows}
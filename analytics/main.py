from fastapi import FastAPI, HTTPException
import sqlite3
import pandas as pd
from pathlib import Path

app = FastAPI(title="Microservice Analytics", description="Service pour l'EDA et les statistiques")

# Chemin absolu
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR.parent / "ingestion" / "donnees_brutes.db"

# --- CACHE EN MEMOIRE ---
_cache_raw_data = None

def get_raw_data_cached():
    """Lit la base une seule fois et garde les données en mémoire."""
    global _cache_raw_data
    if _cache_raw_data is not None:
        return _cache_raw_data
    
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT date, zone, type_energie, consommation FROM donnees", conn)
    conn.close()
    _cache_raw_data = df.to_dict(orient="records")
    return _cache_raw_data

def clear_cache():
    """Vide le cache (à appeler quand on importe de nouvelles données)."""
    global _cache_raw_data
    _cache_raw_data = None

@app.get("/raw_data")
def get_raw_data():
    try:
        data = get_raw_data_cached()
        return {"data": data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/stats")
def get_stats():
    try:
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query("SELECT * FROM donnees", conn)
        conn.close()

        if df.empty:
            return {"message": "Aucune donnée à analyser."}

        total_conso = float(df['consommation'].sum())
        moyenne_conso = float(df['consommation'].mean())
        
        conso_par_zone = df.groupby('zone')['consommation'].sum().to_dict()
        conso_par_type = df.groupby('type_energie')['consommation'].sum().to_dict()

        return {
            "total_consommation": total_conso,
            "moyenne_consommation": moyenne_conso,
            "consommation_par_zone": conso_par_zone,
            "consommation_par_type": conso_par_type
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/trends")
def get_trends():
    try:
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query("SELECT date, consommation FROM donnees", conn)
        conn.close()

        if df.empty:
            return {"message": "Aucune donnée à analyser."}

        df['date'] = pd.to_datetime(df['date'])
        trends = df.groupby('date')['consommation'].sum().reset_index()
        trends['date'] = trends['date'].dt.strftime('%Y-%m-%d')
        
        return {"evolution_temporelle": trends.to_dict(orient="records")}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/clear_cache")
def clear_cache_endpoint():
    """Endpoint à appeler après un import pour forcer le rechargement."""
    clear_cache()
    return {"message": "Cache vidé avec succès."}
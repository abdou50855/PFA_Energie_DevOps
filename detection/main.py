from fastapi import FastAPI
import sqlite3
import pandas as pd
from sklearn.ensemble import IsolationForest
from pathlib import Path

app = FastAPI(title="Microservice Detection (IA)", description="Service de détection des pics")

# Utilisation de chemins absolus
BASE_DIR = Path(__file__).resolve().parent
DB_INGESTION = BASE_DIR.parent / "ingestion" / "donnees_brutes.db"
DB_DETECTION = BASE_DIR / "pics_anomalies.db"

def init_db():
    conn = sqlite3.connect(DB_DETECTION)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS pics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            zone TEXT,
            consommation REAL,
            score_anomalie REAL,
            Severite TEXT,
            Explication TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

@app.post("/detect")
def detect_anomalies(annee: int = None):
    try:
        conn_in = sqlite3.connect(DB_INGESTION)
        
        # 1. Récupération des données
        if annee:
            query = "SELECT * FROM donnees WHERE date LIKE ?"
            df = pd.read_sql_query(query, conn_in, params=(f"{annee}-%",))
            label_annee = f"l'année {annee}"
        else:
            df = pd.read_sql_query("SELECT * FROM donnees", conn_in)
            label_annee = "toutes les données"
            
        conn_in.close()

        if df.empty:
            return {
                "message": f"Aucune donnée trouvée pour {label_annee}.",
                "pics": []
            }

        # 2. Nettoyage de sécurité
        df['consommation'] = pd.to_numeric(df['consommation'], errors='coerce')
        df = df.dropna(subset=['consommation'])

        # --- SUPPRESSION DES DOUBLONS ICI ---
        # On regroupe par date, zone et type_energie, et on fait la somme
        # (C'est ce qui aurait dû être fait à l'ingestion)
        df = df.groupby(['date', 'zone', 'type_energie'], as_index=False)['consommation'].sum()

        if len(df) < 10:
            return {
                "message": f"Pas assez de données uniques pour {label_annee} (minimum 10 lignes requises).",
                "pics": []
            }

        # 3. Calcul de la moyenne globale pour l'explication
        moyenne_generale = df['consommation'].mean()

        # 4. Exécution de l'algorithme IsolationForest
        X = df[['consommation']]
        model = IsolationForest(contamination=0.05, random_state=42)
        df['anomalie'] = model.fit_predict(X)
        df['score_anomalie'] = model.decision_function(X)

        # 5. On garde uniquement les anomalies
        pics_df = df[df['anomalie'] == -1].copy()
        
        if not pics_df.empty:
            pics_df['date'] = pd.to_datetime(pics_df['date']).dt.strftime('%Y-%m-%d')
            pics_df['zone'] = pics_df['zone'].astype(str)
            
            pics_df_final = pics_df[['date', 'zone', 'consommation', 'score_anomalie']]
            pics_df_final = pics_df_final.sort_values(by='date')
            
            # 6. Génération des explications
            explications = []
            severites = []
            
            for index, row in pics_df_final.iterrows():
                conso = row['consommation']
                score = row['score_anomalie']
                ecart = ((conso - moyenne_generale) / moyenne_generale) * 100
                
                if score < -0.15:
                    severite = "🔴 Critique"
                else:
                    severite = "🟠 Modéré"
                
                if ecart > 0:
                    texte = f"Pic de surconsommation de {ecart:.1f}% par rapport à la moyenne."
                else:
                    texte = f"Anomalie (sous-consommation de {abs(ecart):.1f}%)."
                
                severites.append(severite)
                explications.append(texte)
            
            pics_df_final['Severite'] = severites
            pics_df_final['Explication'] = explications
            
            # 7. Sauvegarde
            conn_out = sqlite3.connect(DB_DETECTION)
            pics_df_final.to_sql('pics', conn_out, if_exists='replace', index=False)
            conn_out.close()
            
            return {
                "message": f"{len(pics_df)} pic(s) détecté(s) pour {label_annee}.",
                "pics": pics_df_final.to_dict(orient="records")
            }
        else:
            return {
                "message": f"Aucun pic détecté pour {label_annee}.",
                "pics": []
            }

    except Exception as e:
        return {
            "message": f"Erreur interne : {str(e)}",
            "pics": []
        }
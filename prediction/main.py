from fastapi import FastAPI, HTTPException
import sqlite3
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from pathlib import Path

app = FastAPI(title="Microservice Prédiction", description="Prédit la consommation future avec saisonnalité")

# Chemin absolu vers la base de données d'ingestion
BASE_DIR = Path(__file__).resolve().parent
DB_INGESTION = BASE_DIR.parent / "ingestion" / "donnees_brutes.db"

def benchmark_models(X_train, y_train, X_test, y_test):
    models = {
        "Régression Linéaire": LinearRegression(),
        "Random Forest": RandomForestRegressor(n_estimators=100, random_state=42),
        "Gradient Boosting": GradientBoostingRegressor(n_estimators=100, random_state=42)
    }
    
    results = []
    best_model_name = None
    best_r2 = -float('inf')
    best_model = None
    
    for name, model in models.items():
        model.fit(X_train, y_train)
        predictions = model.predict(X_test)
        
        mae = mean_absolute_error(y_test, predictions)
        rmse = np.sqrt(mean_squared_error(y_test, predictions))
        r2 = r2_score(y_test, predictions)
        
        results.append({
            "Modèle": name,
            "MAE": round(mae, 2),
            "RMSE": round(rmse, 2),
            "R2": round(r2, 4)
        })
        
        if r2 > best_r2:
            best_r2 = r2
            best_model_name = name
            best_model = model
            
    return results, best_model, best_model_name

@app.post("/predict")
def predict_consommation(annee: int = None):
    try:
        conn = sqlite3.connect(DB_INGESTION)
        
        # 1. Récupération des données
        if annee:
            query = "SELECT date, consommation FROM donnees WHERE date LIKE ?"
            df = pd.read_sql_query(query, conn, params=(f"{annee}-%",))
            label = f"l'année {annee}"
        else:
            df = pd.read_sql_query("SELECT date, consommation FROM donnees", conn)
            label = "toutes les données"
            
        conn.close()

        if len(df) < 10:
            raise HTTPException(status_code=400, detail="Pas assez de données pour entraîner le modèle.")

        # 2. Préparation et enrichissement des données (SAISONNALITÉ)
        df['date'] = pd.to_datetime(df['date'])
        df = df.groupby('date')['consommation'].sum().reset_index()
        
        # On crée les variables explicatives
        df['date_ordinal'] = df['date'].map(pd.Timestamp.toordinal)
        df['mois'] = df['date'].dt.month
        df['jour_semaine'] = df['date'].dt.dayofweek
        
        # On sélectionne les colonnes pour le modèle (X)
        features = ['date_ordinal', 'mois', 'jour_semaine']
        
        # 3. Split temporel (80% train, 20% test pour le benchmark)
        train_size = int(len(df) * 0.8)
        train, test = df.iloc[:train_size], df.iloc[train_size:]
        
        X_train = train[features]
        y_train = train['consommation']
        X_test = test[features]
        y_test = test['consommation']
        
        # 4. Benchmark des modèles
        bench_results, best_model, best_model_name = benchmark_models(X_train, y_train, X_test, y_test)
        
        # 5. On ré-entraîne le meilleur modèle sur TOUTES les données
        X_all = df[features]
        y_all = df['consommation']
        best_model.fit(X_all, y_all)
        
        # 6. Prédiction pour les 30 prochains jours
        derniere_date = df['date'].max()
        dates_futures = [derniere_date + pd.Timedelta(days=i) for i in range(1, 31)]
        
        # On crée les features pour les dates futures
        df_futur = pd.DataFrame({'date': dates_futures})
        df_futur['date_ordinal'] = df_futur['date'].map(pd.Timestamp.toordinal)
        df_futur['mois'] = df_futur['date'].dt.month
        df_futur['jour_semaine'] = df_futur['date'].dt.dayofweek
        
        X_futur = df_futur[features]
        predictions = best_model.predict(X_futur)

        # 7. Formatage
        resultats = []
        for date, conso in zip(dates_futures, predictions):
            resultats.append({
                "date": date.strftime('%Y-%m-%d'),
                "consommation_predite": float(max(0, conso))
            })

        return {
            "message": f"Prédictions générées avec succès (Modèle utilisé : {best_model_name}) pour {label}.",
            "benchmark": bench_results,
            "best_model": best_model_name,
            "predictions": resultats
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
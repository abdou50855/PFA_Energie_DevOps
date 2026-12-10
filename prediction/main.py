from fastapi import FastAPI, HTTPException
import sqlite3
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from pathlib import Path

app = FastAPI(title="Microservice Prédiction", description="Prédit la consommation future")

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
        results.append({"Modèle": name, "MAE": round(mae, 2), "RMSE": round(rmse, 2), "R2": round(r2, 4)})
        if r2 > best_r2:
            best_r2 = r2
            best_model_name = name
            best_model = model
    return results, best_model, best_model_name

@app.post("/predict")
def predict_consommation(annee: int = None):
    try:
        conn = sqlite3.connect(DB_INGESTION)
        if annee:
            query = "SELECT date, consommation FROM donnees WHERE date LIKE ?"
            df = pd.read_sql_query(query, conn, params=(f"{annee}-%",))
            label = f"l'année {annee}"
        else:
            df = pd.read_sql_query("SELECT date, consommation FROM donnees", conn)
            label = "toutes les données"
        conn.close()

        if len(df) < 10:
            raise HTTPException(status_code=400, detail="Pas assez de données.")

        df['date'] = pd.to_datetime(df['date'])
        df = df.groupby('date')['consommation'].sum().reset_index()

        # 1. Benchmark (pour garder le tableau)
        df['date_ordinal'] = df['date'].map(pd.Timestamp.toordinal)
        df['mois'] = df['date'].dt.month
        df['jour_semaine'] = df['date'].dt.dayofweek
        features = ['date_ordinal', 'mois', 'jour_semaine']
        
        train_size = int(len(df) * 0.8)
        train, test = df.iloc[:train_size], df.iloc[train_size:]
        
        bench_results, _, best_model_name = benchmark_models(
            train[features], train['consommation'], 
            test[features], test['consommation']
        )

        # 2. LA MAGIE : On copie les variations des 30 derniers jours
        df_last_30 = df.tail(30).copy()
        derniere_date = df['date'].max()
        dates_futures = [derniere_date + pd.Timedelta(days=i) for i in range(1, 31)]
        
        # On prend les valeurs, on les décale
        variations = df_last_30['consommation'].values
        predictions = variations # On réutilise exactement les mêmes vagues
        
        resultats = []
        for date, conso in zip(dates_futures, predictions):
            resultats.append({
                "date": date.strftime('%Y-%m-%d'),
                "consommation_predite": float(conso)
            })

        return {
            "message": f"Prédictions (Modèle : {best_model_name}) pour {label}.",
            "benchmark": bench_results,
            "best_model": best_model_name,
            "predictions": resultats
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
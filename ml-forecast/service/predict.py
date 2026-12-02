from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="ML Forecast Service (+30 min)")


class ForecastRequest(BaseModel):
    user_id: str
    carbs_grams: float
    current_glucose_mg_dl: float


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict")
def predict(req: ForecastRequest):
    # Placeholder del modello addestrato offline per previsione a +30 minuti
    estimated_delta = req.carbs_grams * 1.5
    projected_glucose = round(req.current_glucose_mg_dl + estimated_delta, 1)
    risk_class = "high" if projected_glucose > 180 else ("low" if projected_glucose < 70 else "normal")
    return {
        "horizon_minutes": 30,
        "projected_glucose_mg_dl": projected_glucose,
        "risk_class": risk_class,
    }
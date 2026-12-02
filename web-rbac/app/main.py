import os
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
import httpx

app = FastAPI(title="Web & RBAC Service")

FORECAST_URL = os.getenv("FORECAST_URL", "http://ml-forecast:8001/predict")


class CarbInput(BaseModel):
    carbs_grams: float = Field(..., ge=0, le=300)
    current_glucose_mg_dl: float = Field(..., ge=20, le=600)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/forecast")
async def request_forecast(
    payload: CarbInput,
    x_user_role: str = Header(default="patient"),
    x_user_id: str = Header(default="demo-patient"),
):
    if x_user_role not in {"patient", "doctor", "admin"}:
        raise HTTPException(status_code=403, detail="Invalid role")

    # Nota: log operativo privo di valori clinici e dati personali (GDPR Art. 9)
    print(f"Forecast request received for role={x_user_role}")

    async with httpx.AsyncClient(timeout=3.0) as client:
        response = await client.post(
            FORECAST_URL,
            json={
                "user_id": x_user_id,
                "carbs_grams": payload.carbs_grams,
                "current_glucose_mg_dl": payload.current_glucose_mg_dl,
            },
        )
        response.raise_for_status()
        return response.json()
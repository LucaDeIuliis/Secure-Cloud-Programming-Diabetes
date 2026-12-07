import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
import httpx
import psycopg

FORECAST_URL = os.getenv("FORECAST_URL", "http://ml-forecast:8001/predict")
DB_CONNINFO = (
    f"host={os.getenv('DB_HOST', 'localhost')} "
    f"port={os.getenv('DB_PORT', '5432')} "
    f"dbname={os.getenv('DB_NAME', 'insulin_saas')} "
    f"user={os.getenv('DB_USER', 'app_user')} "
    f"password={os.getenv('DB_PASSWORD', '')}"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    with psycopg.connect(DB_CONNINFO, autocommit=True) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS forecasts (
                id SERIAL PRIMARY KEY,
                user_id TEXT NOT NULL,
                carbs_grams REAL NOT NULL,
                current_glucose REAL NOT NULL,
                projected_glucose REAL NOT NULL,
                risk_class TEXT NOT NULL,
                created_at TIMESTAMPTZ DEFAULT NOW()
            );
        """)
    yield


app = FastAPI(title="Web & RBAC Service", lifespan=lifespan)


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

    # Igiene log GDPR Art. 9: nessun dato clinico o identificativo nei log
    print(f"Forecast request processed for role={x_user_role}")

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
        result = response.json()

    with psycopg.connect(DB_CONNINFO, autocommit=True) as conn:
        conn.execute(
            """
            INSERT INTO forecasts (user_id, carbs_grams, current_glucose, projected_glucose, risk_class)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                x_user_id,
                payload.carbs_grams,
                payload.current_glucose_mg_dl,
                result["projected_glucose_mg_dl"],
                result["risk_class"],
            ),
        )

    return result
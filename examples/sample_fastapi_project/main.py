from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Loan Default Prediction Demo")


class PredictRequest(BaseModel):
    loanAmnt: float
    interestRate: float
    annualIncome: float
    dti: float


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/predict")
def predict(req: PredictRequest):
    score = min(max(req.interestRate / 30 + req.dti / 100, 0), 1)
    return {"default_probability": round(score, 4), "risk_level": "high" if score > 0.6 else "low"}


@app.get("/api/models")
def models():
    return {"models": ["GBDT", "XGBoost", "LightGBM"]}

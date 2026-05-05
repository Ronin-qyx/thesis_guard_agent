import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from main import PredictRequest, predict


def test_predict_returns_probability():
    result = predict(PredictRequest(loanAmnt=10000, interestRate=12.0, annualIncome=80000, dti=18.0))
    assert 0 <= result["default_probability"] <= 1

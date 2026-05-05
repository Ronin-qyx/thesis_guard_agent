from lightgbm import LGBMClassifier
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier


class GossKnnSampler:
    """Demo sampler name used to represent LightGBM++ style sampling."""

    def fit_resample(self, x, y):
        return x, y


def build_models():
    return {
        "gbdt": GradientBoostingClassifier(),
        "xgb": XGBClassifier(eval_metric="logloss"),
        "lgb++": Pipeline([("sampler", GossKnnSampler()), ("model", LGBMClassifier())]),
    }

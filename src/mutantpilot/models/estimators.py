"""Estimators used by MutantPilot, including the zero-shot baselines.

Everything here follows the scikit-learn ``fit``/``predict`` interface and
takes a feature **DataFrame**, so a baseline that simply reads one column is
interchangeable with a gradient-boosted model in the same experiment loop.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin


class SingleFeatureRegressor(RegressorMixin, BaseEstimator):
    """Rank variants by one feature, without learning anything.

    This is how the zero-shot baselines are expressed: a BLOSUM62 score or a
    Grantham distance is already a prediction of how damaging a substitution
    is, so the "model" only has to pick the column and the direction.

    Parameters
    ----------
    feature:
        Column to read.
    sign:
        ``+1`` when a larger value means a fitter variant, ``-1`` when it means
        a more damaging one.
    """

    def __init__(self, feature: str = "blosum62", sign: float = 1.0) -> None:
        self.feature = feature
        self.sign = sign

    def fit(self, X: pd.DataFrame, y=None) -> "SingleFeatureRegressor":  # noqa: N803
        if self.feature not in X.columns:
            raise ValueError(
                f"Feature '{self.feature}' is not available; "
                "check that the model's feature groups include it"
            )
        self.n_features_in_ = X.shape[1]
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:  # noqa: N803
        if self.feature not in X.columns:
            raise ValueError(f"Feature '{self.feature}' is not available at prediction time")
        return self.sign * X[self.feature].to_numpy(dtype=float)


class MeanRegressor(RegressorMixin, BaseEstimator):
    """Predict the training mean for every variant.

    Included so that reported metrics have a floor: a model that cannot beat
    this has learned nothing about which mutations are worse than others.
    """

    def fit(self, X: pd.DataFrame, y) -> "MeanRegressor":  # noqa: N803
        self.mean_ = float(np.mean(np.asarray(y, dtype=float)))
        self.n_features_in_ = X.shape[1]
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:  # noqa: N803
        return np.full(len(X), getattr(self, "mean_", 0.0), dtype=float)

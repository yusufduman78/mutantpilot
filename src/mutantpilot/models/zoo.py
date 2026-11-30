"""The models MutantPilot compares, and the wrapper that trains them.

A model here is a feature recipe plus an estimator. :class:`Predictor` holds
both, so an experiment can hand it a training table of substitutions and then
ask it to score any other substitutions of the same protein - including ones
nobody has measured.

The registry covers three kinds of approach:

* **zero-shot baselines** that need no measurements at all (substitution-matrix
  score, Grantham distance, hydropathy change),
* **a site baseline** that only knows how tolerant each position looked in
  training, which separates "knowing the site" from "knowing the substitution",
* **supervised models** (ridge regression, random forest, gradient boosting,
  a small neural network) over increasing feature sets.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import RidgeCV
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from mutantpilot.features import FEATURE_GROUPS, SEQUENCE_ONLY_GROUPS, FeatureBuilder
from mutantpilot.models.estimators import MeanRegressor, SingleFeatureRegressor

RANDOM_STATE = 0

#: Threads used *inside* a single model fit. Experiment loops that fit many
#: models in parallel set this to 1 so the two levels do not oversubscribe.
INNER_N_JOBS = -1


def _ridge() -> BaseEstimator:
    return Pipeline(
        [
            ("scale", StandardScaler()),
            ("model", RidgeCV(alphas=np.logspace(-2, 4, 13))),
        ]
    )


def _random_forest() -> BaseEstimator:
    return RandomForestRegressor(
        n_estimators=300,
        min_samples_leaf=2,
        max_features=0.3,
        n_jobs=INNER_N_JOBS,
        random_state=RANDOM_STATE,
    )


def _gradient_boosting() -> BaseEstimator:
    from lightgbm import LGBMRegressor

    return LGBMRegressor(
        n_estimators=600,
        learning_rate=0.05,
        num_leaves=31,
        min_child_samples=20,
        subsample=0.8,
        subsample_freq=1,
        colsample_bytree=0.8,
        reg_lambda=1.0,
        n_jobs=INNER_N_JOBS,
        random_state=RANDOM_STATE,
        verbosity=-1,
    )


def _mlp() -> BaseEstimator:
    return Pipeline(
        [
            ("scale", StandardScaler()),
            (
                "model",
                MLPRegressor(
                    hidden_layer_sizes=(128, 64),
                    activation="relu",
                    alpha=1e-3,
                    learning_rate_init=1e-3,
                    max_iter=600,
                    early_stopping=True,
                    n_iter_no_change=20,
                    random_state=RANDOM_STATE,
                ),
            ),
        ]
    )


@dataclass(frozen=True)
class ModelSpec:
    """A named combination of feature groups and an estimator."""

    name: str
    feature_groups: tuple[str, ...]
    estimator: Callable[[], BaseEstimator]
    kind: str  # "zero-shot", "site", "supervised", or "control"
    description: str
    uses_measurements: bool = True


MODEL_SPECS: tuple[ModelSpec, ...] = (
    ModelSpec(
        name="baseline_blosum62",
        feature_groups=("substitution",),
        estimator=lambda: SingleFeatureRegressor(feature="blosum62", sign=1.0),
        kind="zero-shot",
        description="BLOSUM62 score of the substitution; no measurements used.",
        uses_measurements=False,
    ),
    ModelSpec(
        name="baseline_grantham",
        feature_groups=("substitution",),
        estimator=lambda: SingleFeatureRegressor(feature="grantham_distance", sign=-1.0),
        kind="zero-shot",
        description="Negative Grantham chemical distance; no measurements used.",
        uses_measurements=False,
    ),
    ModelSpec(
        name="baseline_hydropathy_change",
        feature_groups=("physchem",),
        estimator=lambda: SingleFeatureRegressor(feature="abs_delta_hydropathy", sign=-1.0),
        kind="zero-shot",
        description="Negative absolute change in Kyte-Doolittle hydropathy.",
        uses_measurements=False,
    ),
    ModelSpec(
        name="baseline_training_mean",
        feature_groups=("identity",),
        estimator=MeanRegressor,
        kind="control",
        description="Predicts the training mean for every variant (metric floor).",
    ),
    ModelSpec(
        name="baseline_site_mean",
        feature_groups=("site_statistics",),
        estimator=lambda: SingleFeatureRegressor(feature="site_mean_effect", sign=1.0),
        kind="site",
        description="Mean measured effect of the mutated position in the training fold.",
    ),
    ModelSpec(
        name="ridge_identity",
        feature_groups=("identity",),
        estimator=_ridge,
        kind="supervised",
        description="Ridge regression on one-hot wild-type and mutant residues.",
    ),
    ModelSpec(
        name="ridge_sequence",
        feature_groups=SEQUENCE_ONLY_GROUPS,
        estimator=_ridge,
        kind="supervised",
        description="Ridge regression on all sequence-derived features.",
    ),
    ModelSpec(
        name="random_forest_sequence",
        feature_groups=SEQUENCE_ONLY_GROUPS,
        estimator=_random_forest,
        kind="supervised",
        description="Random forest on all sequence-derived features.",
    ),
    ModelSpec(
        name="gbm_sequence",
        feature_groups=SEQUENCE_ONLY_GROUPS,
        estimator=_gradient_boosting,
        kind="supervised",
        description="Gradient boosting on all sequence-derived features.",
    ),
    ModelSpec(
        name="mlp_sequence",
        feature_groups=SEQUENCE_ONLY_GROUPS,
        estimator=_mlp,
        kind="supervised",
        description="Two-layer neural network on all sequence-derived features.",
    ),
    ModelSpec(
        name="ridge_full",
        feature_groups=FEATURE_GROUPS,
        estimator=_ridge,
        kind="supervised",
        description="Ridge regression on sequence features plus training site statistics.",
    ),
    ModelSpec(
        name="gbm_full",
        feature_groups=FEATURE_GROUPS,
        estimator=_gradient_boosting,
        kind="supervised",
        description="Gradient boosting on sequence features plus training site statistics.",
    ),
    ModelSpec(
        name="mlp_full",
        feature_groups=FEATURE_GROUPS,
        estimator=_mlp,
        kind="supervised",
        description="Two-layer neural network on sequence features plus site statistics.",
    ),
)

MODEL_REGISTRY: dict[str, ModelSpec] = {spec.name: spec for spec in MODEL_SPECS}

#: A small, fast selection used for quick runs and smoke tests.
QUICK_MODELS = (
    "baseline_blosum62",
    "baseline_site_mean",
    "ridge_sequence",
    "gbm_full",
)


def model_spec(name: str) -> ModelSpec:
    if name not in MODEL_REGISTRY:
        raise KeyError(f"Unknown model '{name}'. Known models: {sorted(MODEL_REGISTRY)}")
    return MODEL_REGISTRY[name]


@dataclass
class Predictor:
    """A fitted feature builder and estimator, ready to score substitutions."""

    spec: ModelSpec
    #: Sequences for targets outside the assay panel, keyed as in ``dms_id``.
    sequences: dict[str, str] | None = None
    builder: FeatureBuilder = field(init=False)
    estimator: BaseEstimator = field(init=False)

    def __post_init__(self) -> None:
        self.builder = FeatureBuilder(
            groups=self.spec.feature_groups, sequences=self.sequences
        )
        self.estimator = self.spec.estimator()

    @property
    def name(self) -> str:
        return self.spec.name

    def fit(self, frame: pd.DataFrame, target: str = "dms_score") -> "Predictor":
        """Fit on a table of measured substitutions."""

        if target not in frame.columns:
            raise ValueError(f"Training table has no '{target}' column")
        features = self.builder.fit_transform(frame, target=target)
        self.estimator.fit(features, frame[target].to_numpy(dtype=float))
        return self

    def predict(self, frame: pd.DataFrame) -> np.ndarray:
        """Score substitutions; measured effects are not required."""

        features = self.builder.transform(frame)
        return np.asarray(self.estimator.predict(features), dtype=float).ravel()

    def feature_importance(self) -> pd.Series | None:
        """Feature importances or linear coefficients, when the model has them."""

        names = self.builder.feature_names_ or []
        estimator = self.estimator
        if isinstance(estimator, Pipeline):
            estimator = estimator[-1]
        values = getattr(estimator, "feature_importances_", None)
        if values is None:
            values = getattr(estimator, "coef_", None)
        if values is None:
            return None
        values = np.asarray(values, dtype=float).ravel()
        if len(values) != len(names):
            return None
        return pd.Series(values, index=names).sort_values(key=np.abs, ascending=False)


def build(name: str, sequences: dict[str, str] | None = None) -> Predictor:
    """Create an unfitted predictor by model name."""

    return Predictor(model_spec(name), sequences=sequences)

import math
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def calculate_75_predictor(attended: int, total: int) -> dict:
    """Compute attendance percentage, risk status slab, and classes needed/skippable for 75%."""
    if total <= 0:
        return {
            "attended": 0,
            "total": 0,
            "percentage": 0.0,
            "status": "No Classes",
            "classes_needed_for_75": 0,
            "safe_classes_can_miss": 0,
            "guidance": "No classes recorded yet.",
        }

    pct = round((attended / total) * 100.0, 2)
    if pct < 75.0:
        needed = max(0, math.ceil(3 * total - 4 * attended))
        skippable = 0
        if pct >= 65.0:
            status = "At Risk"
            guidance = (
                f"Attend the next {needed} consecutive class(es) to reach 75% "
                f"(currently eligible for medical condonation if >=65%)."
            )
        else:
            status = "Critical"
            guidance = (
                f"Critical shortage! Attend the next {needed} consecutive class(es) "
                f"to recover to 75%."
            )
    else:
        needed = 0
        skippable = max(0, math.floor((4 * attended - 3 * total) / 3))
        status = "Safe" if pct >= 80.0 else "Borderline"
        guidance = (
            f"On track ({pct}%). You can safely miss up to {skippable} upcoming class(es) "
            f"and still remain at or above 75%."
        )

    return {
        "attended": attended,
        "total": total,
        "percentage": pct,
        "status": status,
        "classes_needed_for_75": needed,
        "safe_classes_can_miss": skippable,
        "guidance": guidance,
    }


class AcademicMLEngine:
    """Combines RandomForest risk classification with an MLP Deep Learning score predictor."""

    def __init__(self) -> None:
        self.risk_classifier: RandomForestClassifier | None = None
        self.dl_score_predictor: Pipeline | None = None
        self.trained_samples: int = 0
        self._train_models()

    def _train_models(self) -> None:
        rng = np.random.default_rng(42)
        n = 500
        attendance_pct = rng.uniform(45.0, 99.0, n)
        internal_avg_pct = rng.uniform(35.0, 98.0, n)
        recent_trend = rng.uniform(-12.0, 12.0, n)
        missed_streak = rng.integers(0, 7, n)

        X = np.column_stack(
            [attendance_pct, internal_avg_pct, recent_trend, missed_streak]
        )

        # Synthetic realistic university relationship for final exam score & risk
        noise = rng.normal(0, 3.0, n)
        final_score = np.clip(
            0.35 * attendance_pct
            + 0.58 * internal_avg_pct
            + 0.45 * recent_trend
            - 1.4 * missed_streak
            + 6.0
            + noise,
            25.0,
            99.0,
        )

        # Risk label: 0 = Low Risk, 1 = Moderate Risk, 2 = High Risk
        risk_labels = np.where(
            (attendance_pct < 68.0) | ((attendance_pct < 75.0) & (recent_trend < 0)) | (internal_avg_pct < 48.0),
            2,
            np.where((attendance_pct < 78.0) | (internal_avg_pct < 62.0), 1, 0),
        )

        self.risk_classifier = RandomForestClassifier(
            n_estimators=80, max_depth=6, random_state=42
        )
        self.risk_classifier.fit(X, risk_labels)

        self.dl_score_predictor = Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "mlp",
                    MLPRegressor(
                        hidden_layer_sizes=(32, 16),
                        activation="relu",
                        max_iter=1200,
                        early_stopping=True,
                        random_state=42,
                    ),
                ),
            ]
        )
        self.dl_score_predictor.fit(X, final_score)
        self.trained_samples = n

    def predict_student_outcome(
        self,
        attendance_pct: float,
        internal_avg_pct: float,
        recent_trend: float = 0.0,
        missed_streak: int = 0,
    ) -> dict:
        features = np.array(
            [[attendance_pct, internal_avg_pct, recent_trend, float(missed_streak)]]
        )
        probs = self.risk_classifier.predict_proba(features)[0]
        pred_class = int(self.risk_classifier.predict(features)[0])
        risk_map = {0: "Low Risk", 1: "Moderate Risk", 2: "High Risk"}

        predicted_final_pct = float(
            np.clip(self.dl_score_predictor.predict(features)[0], 20.0, 99.0)
        )
        predicted_sgpa = round(min(10.0, max(0.0, predicted_final_pct / 10.0 + 0.35)), 2)

        return {
            "risk_level": risk_map[pred_class],
            "risk_probabilities": {
                "low": round(float(probs[0]) * 100, 1),
                "moderate": round(float(probs[1]) * 100, 1),
                "high": round(float(probs[2]) * 100, 1),
            },
            "predicted_final_percentage": round(predicted_final_pct, 1),
            "predicted_sgpa": predicted_sgpa,
            "models_used": [
                "RandomForestClassifier (Attendance & Academic Risk)",
                "MLPRegressor Neural Network [32, 16 ReLU] (Projected Score & SGPA)",
            ],
        }

    def metadata(self) -> dict:
        return {
            "ml_model": "RandomForestClassifier (80 trees, depth 6)",
            "dl_model": "MLPRegressor Neural Network (2 hidden layers: 32 -> 16, ReLU)",
            "training_samples": self.trained_samples,
            "features": [
                "attendance_pct",
                "internal_avg_pct",
                "recent_trend",
                "missed_streak",
            ],
        }


ml_engine = AcademicMLEngine()

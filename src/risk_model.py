"""
FDIS - Risk Prediction Model
Supports real dataset (credit_risk_dataset.csv) with fallback to synthetic data.
"""

import numpy as np
import os
import pickle

MODEL_PATH   = os.path.join(os.path.dirname(__file__), "../models/risk_model.pkl")
DATASET_PATH = os.path.join(os.path.dirname(__file__), "../data/credit_risk_dataset.csv")


def _load_real_data():
    """
    Load and preprocess the Kaggle Credit Risk Dataset.
    URL: https://www.kaggle.com/datasets/laotse/credit-risk-dataset
    Place downloaded CSV at: FDIS_Project/data/credit_risk_dataset.csv
    """
    import pandas as pd

    df = pd.read_csv(DATASET_PATH)
    df = df.dropna()

    # Engineer FDIS-compatible features from dataset columns
    df["savings_rate"]  = np.clip(100 - df["loan_percent_income"] * 100, 0, 50)
    df["expense_ratio"] = np.clip(df["loan_percent_income"] * 100 + 30, 40, 100)
    df["debt_ratio"]    = np.clip(df["loan_percent_income"] * 100, 0, 80)
    df["liquid_months"] = np.clip(df["person_income"] / 12000, 0, 12)
    df["stress_score"]  = np.clip(df["loan_int_rate"] * 3, 0, 100)

    def label_row(row):
        score = 0
        if row["savings_rate"] < 10:   score += 2
        elif row["savings_rate"] < 20: score += 1
        if row["expense_ratio"] > 85:  score += 2
        elif row["expense_ratio"] > 70: score += 1
        if row["debt_ratio"] > 40:     score += 2
        elif row["debt_ratio"] > 20:   score += 1
        if row["liquid_months"] < 1:   score += 1
        if row.get("loan_status", 0) == 1: score += 2
        if score >= 5: return 2
        elif score >= 2: return 1
        else: return 0

    df["risk_label"] = df.apply(label_row, axis=1)

    feature_cols = ["savings_rate","expense_ratio","debt_ratio","liquid_months","stress_score"]
    X = df[feature_cols].values
    y = df["risk_label"].values

    print(f"Real dataset loaded: {len(df)} samples")
    print(f"Class distribution: Low={sum(y==0)}, Medium={sum(y==1)}, High={sum(y==2)}")
    return X, y


def _generate_synthetic_data(n=1000, seed=42):
    """Fallback synthetic data when no real dataset is present."""
    rng = np.random.default_rng(seed)
    savings_rate  = rng.uniform(0, 50, n)
    expense_ratio = rng.uniform(40, 100, n)
    debt_ratio    = rng.uniform(0, 80, n)
    liquid_months = rng.uniform(0, 12, n)
    stress_score  = rng.uniform(0, 100, n)

    labels = []
    for s, e, d, l in zip(savings_rate, expense_ratio, debt_ratio, liquid_months):
        score = 0
        if s < 10: score += 2
        elif s < 20: score += 1
        if e > 85: score += 2
        elif e > 70: score += 1
        if d > 40: score += 2
        elif d > 20: score += 1
        if l < 1: score += 1
        labels.append(2 if score >= 4 else 1 if score >= 2 else 0)

    X = np.column_stack([savings_rate, expense_ratio, debt_ratio, liquid_months, stress_score])
    y = np.array(labels)
    print(f"Synthetic data generated: {n} samples (no real dataset found)")
    return X, y


def train_and_save_model():
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import accuracy_score, classification_report

    try:
        X, y = _load_real_data()
        data_source = "real"
    except Exception as e:
        print(f"Real dataset not available ({e}). Using synthetic data.")
        X, y = _generate_synthetic_data()
        data_source = "synthetic"

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=10,
        min_samples_split=5,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    acc    = accuracy_score(y_test, y_pred)

    print(f"\nModel trained on {data_source} data | Accuracy: {acc:.2%}")
    print(classification_report(y_test, y_pred,
                                target_names=["Low Risk","Medium Risk","High Risk"]))

    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    with open(MODEL_PATH, "wb") as f:
        pickle.dump({"model": model, "accuracy": acc, "data_source": data_source}, f)

    return model, acc, data_source


def load_or_train_model():
    if os.path.exists(MODEL_PATH):
        with open(MODEL_PATH, "rb") as f:
            saved = pickle.load(f)
        if isinstance(saved, dict):
            return saved["model"], saved.get("accuracy"), saved.get("data_source","unknown")
        return saved, None, "unknown"
    model, acc, src = train_and_save_model()
    return model, acc, src


def predict_risk(metrics: dict):
    model, _, _ = load_or_train_model()

    features = np.array([[
        metrics["savings_rate"],
        metrics["expense_ratio"],
        metrics["debt_ratio"],
        metrics["liquid_months"],
        metrics["financial_stress_score"],
    ]])

    idx   = model.predict(features)[0]
    proba = model.predict_proba(features)[0]
    labels = ["Low Risk", "Medium Risk", "High Risk"]

    return {
        "risk_index":    int(idx),
        "risk_label":    labels[int(idx)],
        "confidence":    round(float(proba[int(idx)]), 3),
        "probabilities": {labels[i]: round(float(p), 3) for i, p in enumerate(proba)},
    }


def get_model_info():
    if os.path.exists(MODEL_PATH):
        with open(MODEL_PATH, "rb") as f:
            saved = pickle.load(f)
        if isinstance(saved, dict):
            return {
                "accuracy":    saved.get("accuracy", "N/A"),
                "data_source": saved.get("data_source", "unknown"),
            }
    return {"accuracy": "N/A", "data_source": "not trained yet"}

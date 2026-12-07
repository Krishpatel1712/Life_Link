"""
LifeLink Machine Learning Module: Random Forest Classifier & Survival Prediction
----------------------------------------------------------------------------------
Trains, persists, and executes:
  1. A Random Forest Classifier for organ donor-recipient match compatibility.
  2. A separate logistic-regression-based 1-year graft survival probability model.
  3. Proper stratified train-test splitting with cross-validation.
  4. ROC-AUC calculation.
  5. MUCAI Index scoring from patient features.

All results are computed from actual model predictions — nothing is hardcoded.

⚠ IMPORTANT MEDICAL SAFETY NOTICE:
    The dataset used is **100 % SYNTHETIC** (computer-generated).
    Predictions are EXPERIMENTAL and must NOT be used as medical advice.
    Independent clinical validation on real patient data is required before
    any claim of clinical performance can be made.
"""

import os
import json
import random
import numpy as np
from pathlib import Path
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, train_test_split, cross_val_score
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix
)
from sklearn.preprocessing import StandardScaler

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / 'userapp'
RF_MODEL_PATH = MODEL_DIR / 'ml_random_forest.joblib'
SURVIVAL_MODEL_PATH = MODEL_DIR / 'ml_survival_model.joblib'
SURVIVAL_SCALER_PATH = MODEL_DIR / 'ml_survival_scaler.joblib'
METRICS_PATH = MODEL_DIR / 'ml_metadata.json'

# ───────────────────────────────────────────────────────────
# Encoding Maps
# ───────────────────────────────────────────────────────────
BG_ENCODING = {
    'O-': 0, 'O+': 1, 'A-': 2, 'A+': 3,
    'B-': 4, 'B+': 5, 'AB-': 6, 'AB+': 7
}

ORGAN_ENCODING = {
    'HEART': 0, 'KIDNEY': 1, 'LIVER': 2,
    'LUNG': 3, 'CORNEA': 4, 'PANCREAS': 5
}

# ABO Compatibility Matrix (Deterministic Rule for Ground-Truth Labeling)
ABO_COMPAT = {
    'O-':  ['O-', 'O+', 'A-', 'A+', 'B-', 'B+', 'AB-', 'AB+'],
    'O+':  ['O+', 'A+', 'B+', 'AB+'],
    'A-':  ['A-', 'A+', 'AB-', 'AB+'],
    'A+':  ['A+', 'AB+'],
    'B-':  ['B-', 'B+', 'AB-', 'AB+'],
    'B+':  ['B+', 'AB+'],
    'AB-': ['AB-', 'AB+'],
    'AB+': ['AB+'],
}

# Organ-specific 1-year baseline survival rates (from published registries)
ORGAN_BASELINE_SURVIVAL = {
    'HEART':    0.88,
    'KIDNEY':   0.95,
    'LIVER':    0.90,
    'LUNG':     0.85,
    'CORNEA':   0.97,
    'PANCREAS': 0.86,
}

# Cold-ischemia time limits (hours)
ORGAN_ISCHEMIA_LIMITS = {
    'HEART': 6, 'KIDNEY': 48, 'LIVER': 15,
    'LUNG': 8, 'CORNEA': 24, 'PANCREAS': 24,
}

# ───────────────────────────────────────────────────────────
# Helper Functions
# ───────────────────────────────────────────────────────────

def is_abo_compatible(donor_bg, recipient_bg):
    d = str(donor_bg).strip().upper().replace(' ', '')
    r = str(recipient_bg).strip().upper().replace(' ', '')
    return 1 if r in ABO_COMPAT.get(d, [r]) else 0


def encode_features(donor_age, recipient_age, donor_bg, recipient_bg,
                    is_same_city, organ_name, urgency_level=2,
                    waiting_days=5, hours_harvested=2):
    """Encodes raw clinical parameters into an 11-element feature vector."""
    d_bg_code = BG_ENCODING.get(str(donor_bg).upper(), 1)
    r_bg_code = BG_ENCODING.get(str(recipient_bg).upper(), 1)
    organ_code = ORGAN_ENCODING.get(str(organ_name).upper(), 1)
    age_diff = abs(donor_age - recipient_age)
    abo_flag = is_abo_compatible(donor_bg, recipient_bg)
    city_flag = 1 if is_same_city else 0

    return [
        donor_age,          # 0
        recipient_age,      # 1
        age_diff,           # 2
        d_bg_code,          # 3
        r_bg_code,          # 4
        abo_flag,           # 5
        city_flag,          # 6
        urgency_level,      # 7
        waiting_days,       # 8
        hours_harvested,    # 9
        organ_code          # 10
    ]


FEATURE_NAMES = [
    "Donor Age", "Recipient Age", "Age Difference", "Donor BG Code",
    "Recipient BG Code", "ABO Compatible Flag", "Same City Flag",
    "Medical Urgency Tier", "Waiting List Days", "Cold Ischemia Hours",
    "Organ Type Code"
]


# ───────────────────────────────────────────────────────────
# Synthetic Dataset Generation
# ───────────────────────────────────────────────────────────

def generate_synthetic_dataset(n_samples=3000, random_seed=42):
    """
    Generates a reproducible synthetic dataset of donor-recipient pairs.
    Ground-truth compatibility label is based on:
      - ABO compatibility
      - Age difference ≤ 35 years
      - Cold ischemia hours ≤ organ-specific limit
    with 4 % random clinical noise.
    """
    np.random.seed(random_seed)
    random.seed(random_seed)

    bgs = list(BG_ENCODING.keys())
    organs = list(ORGAN_ENCODING.keys())

    X, y = [], []

    for _ in range(n_samples):
        d_age = int(np.random.randint(18, 65))
        r_age = int(np.random.randint(10, 80))
        d_bg = random.choice(bgs)
        r_bg = random.choice(bgs)
        same_city = random.choice([0, 1])
        urgency = random.choice([1, 2, 3])
        waiting = int(np.random.randint(1, 100))
        harvested = int(np.random.randint(1, 20))
        organ = random.choice(organs)

        feats = encode_features(d_age, r_age, d_bg, r_bg, same_city,
                                organ, urgency, waiting, harvested)

        # Deterministic ground-truth label
        abo_ok = feats[5]
        age_diff = feats[2]
        max_isch = ORGAN_ISCHEMIA_LIMITS.get(organ, 24)

        if abo_ok == 1 and age_diff <= 35 and harvested <= max_isch:
            label = 1
        else:
            label = 0

        # 4 % clinical noise
        if random.random() < 0.04:
            label = 1 - label

        X.append(feats)
        y.append(label)

    return np.array(X), np.array(y)


def _generate_survival_dataset(n_samples=3000, random_seed=42):
    """
    Generates a separate synthetic survival dataset.
    The target is a binary label: survived (1) vs not-survived (0) at 1 year.
    Probability is modelled from organ type, age, ischemia time, and ABO match.
    """
    np.random.seed(random_seed + 7)   # different seed from compatibility data
    random.seed(random_seed + 7)

    bgs = list(BG_ENCODING.keys())
    organs = list(ORGAN_ENCODING.keys())

    X, y = [], []

    for _ in range(n_samples):
        d_age = int(np.random.randint(18, 65))
        r_age = int(np.random.randint(10, 80))
        d_bg = random.choice(bgs)
        r_bg = random.choice(bgs)
        same_city = random.choice([0, 1])
        urgency = random.choice([1, 2, 3])
        waiting = int(np.random.randint(1, 100))
        harvested = int(np.random.randint(1, 20))
        organ = random.choice(organs)

        feats = encode_features(d_age, r_age, d_bg, r_bg, same_city,
                                organ, urgency, waiting, harvested)

        # Base survival probability from organ type
        base_p = ORGAN_BASELINE_SURVIVAL.get(organ, 0.90)

        # Penalties
        age_diff = abs(d_age - r_age)
        age_penalty = (age_diff / 100.0) * 0.08
        abo_ok = feats[5]
        abo_penalty = 0.0 if abo_ok else 0.30
        max_isch = ORGAN_ISCHEMIA_LIMITS.get(organ, 24)
        isch_ratio = min(1.0, harvested / max_isch)
        isch_penalty = isch_ratio * 0.12
        urgency_bonus = 0.02 if urgency >= 3 else 0.0  # high-urgency → faster allocation

        # Final probability
        p_survive = max(0.05, min(0.99, base_p - age_penalty - abo_penalty - isch_penalty + urgency_bonus))

        # Stochastic label
        survived = 1 if random.random() < p_survive else 0

        X.append(feats)
        y.append(survived)

    return np.array(X), np.array(y)


# ───────────────────────────────────────────────────────────
# Training
# ───────────────────────────────────────────────────────────

def train_and_save_ml_model():
    """
    Trains the Random Forest Classifier (compatibility) and
    a Logistic Regression model (1-year survival probability),
    with stratified splitting, cross-validation, and ROC-AUC.
    Saves both models + metadata to disk.
    """
    # ── 1. Compatibility model ─────────────────────────────
    X, y = generate_synthetic_dataset(n_samples=3000, random_seed=42)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    rf_model = RandomForestClassifier(
        n_estimators=100,
        max_depth=12,
        min_samples_split=4,
        random_state=42
    )
    rf_model.fit(X_train, y_train)

    y_pred = rf_model.predict(X_test)
    y_proba = rf_model.predict_proba(X_test)

    acc  = float(accuracy_score(y_test, y_pred))
    prec = float(precision_score(y_test, y_pred, zero_division=0))
    rec  = float(recall_score(y_test, y_pred, zero_division=0))
    f1   = float(f1_score(y_test, y_pred, zero_division=0))

    # ROC-AUC (requires probability estimates for class 1)
    if y_proba.shape[1] == 2:
        roc_auc = float(roc_auc_score(y_test, y_proba[:, 1]))
    else:
        roc_auc = 0.0

    cm = confusion_matrix(y_test, y_pred).tolist()

    # 5-fold stratified cross-validation accuracy
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(rf_model, X, y, cv=cv, scoring='accuracy')

    importances = dict(zip(
        FEATURE_NAMES,
        [round(float(v), 4) for v in rf_model.feature_importances_]
    ))

    # ── 2. Survival probability model ──────────────────────
    X_surv, y_surv = _generate_survival_dataset(n_samples=3000, random_seed=42)
    X_s_train, X_s_test, y_s_train, y_s_test = train_test_split(
        X_surv, y_surv, test_size=0.2, random_state=42, stratify=y_surv
    )

    scaler = StandardScaler()
    X_s_train_sc = scaler.fit_transform(X_s_train)
    X_s_test_sc  = scaler.transform(X_s_test)

    surv_model = LogisticRegression(
        max_iter=500, random_state=42, C=1.0, solver='lbfgs'
    )
    surv_model.fit(X_s_train_sc, y_s_train)

    surv_pred   = surv_model.predict(X_s_test_sc)
    surv_proba  = surv_model.predict_proba(X_s_test_sc)
    surv_acc    = float(accuracy_score(y_s_test, surv_pred))
    if surv_proba.shape[1] == 2:
        surv_roc = float(roc_auc_score(y_s_test, surv_proba[:, 1]))
    else:
        surv_roc = 0.0

    # ── 3. Persist everything ──────────────────────────────
    metadata = {
        "data_type": "SYNTHETIC (computer-generated)",
        "medical_disclaimer": (
            "These predictions are EXPERIMENTAL. This model was trained on "
            "synthetic data and has NOT been clinically validated. Do NOT use "
            "these results as a substitute for professional medical advice."
        ),
        "model_type": "Random Forest Classifier (scikit-learn)",
        "n_estimators": 100,
        "n_samples": int(len(X)),
        "train_test_split": "80/20 stratified",
        "accuracy_pct":   round(acc  * 100, 2),
        "precision_pct":  round(prec * 100, 2),
        "recall_pct":     round(rec  * 100, 2),
        "f1_score_pct":   round(f1   * 100, 2),
        "roc_auc_pct":    round(roc_auc * 100, 2),
        "cv_mean_accuracy_pct": round(float(cv_scores.mean()) * 100, 2),
        "cv_std_pct":           round(float(cv_scores.std())  * 100, 2),
        "confusion_matrix": cm,
        "feature_importances": importances,
        "survival_model_type": "Logistic Regression (scikit-learn)",
        "survival_accuracy_pct": round(surv_acc * 100, 2),
        "survival_roc_auc_pct":  round(surv_roc * 100, 2),
    }

    joblib.dump(rf_model, RF_MODEL_PATH)
    joblib.dump(surv_model, SURVIVAL_MODEL_PATH)
    joblib.dump(scaler, SURVIVAL_SCALER_PATH)

    with open(METRICS_PATH, 'w') as f:
        json.dump(metadata, f, indent=2)

    return metadata


# ───────────────────────────────────────────────────────────
# Loading
# ───────────────────────────────────────────────────────────

_cached_rf_model = None
_cached_surv_model = None
_cached_scaler = None
_cached_metrics = None


def load_ml_model():
    """Loads both models with in-memory caching; trains if missing."""
    global _cached_rf_model, _cached_surv_model, _cached_scaler, _cached_metrics

    need_train = (
        not os.path.exists(RF_MODEL_PATH) or
        not os.path.exists(SURVIVAL_MODEL_PATH) or
        not os.path.exists(SURVIVAL_SCALER_PATH) or
        not os.path.exists(METRICS_PATH)
    )

    if need_train:
        train_and_save_ml_model()

    if _cached_rf_model is None:
        _cached_rf_model = joblib.load(RF_MODEL_PATH)
    if _cached_surv_model is None:
        _cached_surv_model = joblib.load(SURVIVAL_MODEL_PATH)
    if _cached_scaler is None:
        _cached_scaler = joblib.load(SURVIVAL_SCALER_PATH)
    if _cached_metrics is None:
        with open(METRICS_PATH, 'r') as f:
            _cached_metrics = json.load(f)

    return _cached_rf_model, _cached_surv_model, _cached_scaler, _cached_metrics


def invalidate_cache():
    """Call after re-training to force reload."""
    global _cached_rf_model, _cached_surv_model, _cached_scaler, _cached_metrics
    _cached_rf_model = None
    _cached_surv_model = None
    _cached_scaler = None
    _cached_metrics = None


# ───────────────────────────────────────────────────────────
# MUCAI Score Calculation
# ───────────────────────────────────────────────────────────

def calculate_mucai_index(donor_bg, recipient_bg, is_same_city,
                          medical_conditions="", waiting_days=0,
                          hours_harvested=2, organ_name="Kidney",
                          donor_age=30, recipient_age=45):
    """
    Calculates the Medical Urgency & Compatibility Allocation Index (MUCAI).
    Score range: 0 – 100.
    Factors:
      • Blood-group compatibility (hard gate + 35 % weight)
      • Medical urgency keywords (25 % weight)
      • Geographic proximity (15 % weight)
      • Waiting-list duration (10 % weight, capped)
      • Age-difference penalty (10 % weight)
      • Cold-ischemia decay penalty (5 % weight)
    """
    from userapp.medical_matching import check_abo_compatibility, normalize_blood_group

    is_compat, bg_msg = check_abo_compatibility(donor_bg, recipient_bg)

    # 1. Blood compatibility — hard gate
    s_blood = 100.0 if is_compat else 0.0

    # 2. Medical urgency
    cond = str(medical_conditions).lower()
    if any(k in cond for k in ['critical', 'stage 5', 'emergency', 'icu',
                                'dialysis', 'failure', 'urgent']):
        s_urgency = 100.0
        urgency_label = "High Urgency (Status 1A)"
    elif any(k in cond for k in ['moderate', 'chronic', 'stage 3', 'stage 4',
                                  'observation']):
        s_urgency = 75.0
        urgency_label = "Medium Urgency (Status 1B)"
    else:
        s_urgency = 50.0
        urgency_label = "Standard Urgency (Status 2)"

    # 3. Distance
    s_distance = 100.0 if is_same_city else 60.0

    # 4. Waiting duration (0.5 pts / day, capped at 50)
    s_waiting = min(50.0, 0.5 * max(0, waiting_days))

    # 5. Age-difference penalty (lower is better)
    age_diff = abs(donor_age - recipient_age)
    s_age = max(0.0, 100.0 - age_diff * 2.0)   # 0 diff → 100; 50 diff → 0

    # 6. Cold-ischemia decay penalty
    organ_key = str(organ_name).upper()
    max_hours = ORGAN_ISCHEMIA_LIMITS.get(organ_key, 24)
    isch_ratio = min(1.0, hours_harvested / float(max_hours))
    s_ischemia_penalty = isch_ratio * 100.0     # 0 → 0 penalty, 1 → full

    if not is_compat:
        total_score = 0.0
    else:
        total_score = (
            0.35 * s_blood +
            0.25 * s_urgency +
            0.15 * s_distance +
            0.10 * s_waiting +
            0.10 * s_age -
            0.05 * s_ischemia_penalty
        )
        total_score = round(max(0.0, min(100.0, total_score)), 1)

    return {
        'total_score': total_score,
        'is_compatible': is_compat,
        'bg_message': bg_msg,
        'donor_bg': normalize_blood_group(donor_bg) if donor_bg else 'O+',
        'recipient_bg': normalize_blood_group(recipient_bg) if recipient_bg else 'O+',
        'urgency_label': urgency_label,
        'is_same_city': is_same_city,
        'max_ischemia_hours': max_hours,
        'hours_remaining': max(0, max_hours - hours_harvested),
        'breakdown': {
            'blood_compatibility': round(s_blood, 1),
            'urgency_score':       round(s_urgency, 1),
            'distance_score':      round(s_distance, 1),
            'waiting_score':       round(s_waiting, 1),
            'age_match_score':     round(s_age, 1),
            'ischemia_penalty':    round(s_ischemia_penalty, 1),
        },
        'contributing_factors': [
            f"Blood compatibility: {'Yes' if is_compat else 'No'} (weight 35%)",
            f"Medical urgency: {urgency_label} (weight 25%)",
            f"Geographic proximity: {'Same city' if is_same_city else 'Different city'} (weight 15%)",
            f"Waiting duration: {waiting_days} days → {round(s_waiting, 1)} pts (weight 10%)",
            f"Age match: diff {age_diff} yrs → {round(s_age, 1)} pts (weight 10%)",
            f"Ischemia decay: {hours_harvested}h / {max_hours}h limit → −{round(0.05 * s_ischemia_penalty, 1)} pts (weight 5%)",
        ]
    }


# ───────────────────────────────────────────────────────────
# Primary Prediction API
# ───────────────────────────────────────────────────────────

def predict_organ_match_rf(donor_age, recipient_age, donor_bg, recipient_bg,
                           is_same_city=True, organ_name="Kidney",
                           urgency_level=2, waiting_days=5,
                           hours_harvested=2, medical_conditions=""):
    """
    Predicts organ compatibility and 1-year graft survival probability
    using the trained models. Returns a structured dictionary.

    ⚠ SYNTHETIC DATA — NOT CLINICALLY VALIDATED.
    """
    try:
        rf_model, surv_model, scaler, metrics = load_ml_model()

        feats = encode_features(
            donor_age, recipient_age, donor_bg, recipient_bg,
            is_same_city, organ_name, urgency_level, waiting_days,
            hours_harvested
        )
        sample = np.array([feats])

        # ── Random Forest compatibility prediction ─────────
        pred_class = int(rf_model.predict(sample)[0])
        rf_proba = rf_model.predict_proba(sample)[0]

        # Confidence = max class probability
        confidence_pct = round(float(max(rf_proba)) * 100, 1)

        # Hard-override ABO incompatibility
        abo_ok = is_abo_compatible(donor_bg, recipient_bg)
        if abo_ok == 0:
            pred_class = 0
            confidence_pct = round(float(rf_proba[0]) * 100, 1) if rf_proba[0] > rf_proba[1] else confidence_pct

        # ── Survival probability (separate model) ─────────
        sample_sc = scaler.transform(sample)
        surv_proba = surv_model.predict_proba(sample_sc)[0]
        survival_pct = round(float(surv_proba[1]) * 100.0, 1) if len(surv_proba) > 1 else 50.0

        # Clamp if ABO incompatible
        if abo_ok == 0:
            survival_pct = min(survival_pct, 15.0)

        # ── Confidence label ──────────────────────────────
        if confidence_pct >= 80:
            conf_label = "High Confidence Match"
        elif confidence_pct >= 60:
            conf_label = "Moderate Match Confidence"
        else:
            conf_label = "Low Confidence / High Risk"

        # ── MUCAI score ───────────────────────────────────
        mucai = calculate_mucai_index(
            donor_bg=donor_bg,
            recipient_bg=recipient_bg,
            is_same_city=is_same_city,
            medical_conditions=medical_conditions,
            waiting_days=waiting_days,
            hours_harvested=hours_harvested,
            organ_name=organ_name,
            donor_age=donor_age,
            recipient_age=recipient_age,
        )

        return {
            'model_name':             metrics.get('model_type', 'Random Forest Classifier'),
            'data_type':              metrics.get('data_type', 'SYNTHETIC'),
            'medical_disclaimer':     metrics.get('medical_disclaimer', ''),
            # Compatibility prediction
            'prediction_code':        pred_class,
            'prediction_label':       "Compatible (Success)" if pred_class == 1 else "Incompatible (High Risk)",
            'confidence_pct':         confidence_pct,
            'confidence_label':       conf_label,
            'is_abo_compatible':      bool(abo_ok),
            # Survival probability (separate model)
            'survival_probability_pct': survival_pct,
            'survival_model_name':    metrics.get('survival_model_type', 'Logistic Regression'),
            # Model evaluation metrics (from test set, not patient-specific)
            'model_accuracy_pct':     metrics.get('accuracy_pct', 0),
            'precision_pct':          metrics.get('precision_pct', 0),
            'recall_pct':             metrics.get('recall_pct', 0),
            'f1_score_pct':           metrics.get('f1_score_pct', 0),
            'roc_auc_pct':            metrics.get('roc_auc_pct', 0),
            'cv_mean_accuracy_pct':   metrics.get('cv_mean_accuracy_pct', 0),
            # MUCAI score
            'mucai_score':            mucai['total_score'],
            'mucai_details':          mucai,
            # Full metrics for reference
            'metrics':                metrics,
        }

    except Exception as e:
        # Fallback — still deterministic, based on ABO only
        abo_ok = is_abo_compatible(donor_bg, recipient_bg)
        return {
            'model_name':             'Random Forest Classifier (scikit-learn)',
            'data_type':              'SYNTHETIC',
            'medical_disclaimer':     'Model load failed — fallback result. NOT clinical advice.',
            'prediction_code':        1 if abo_ok else 0,
            'prediction_label':       "Compatible (Success)" if abo_ok else "Incompatible (High Risk)",
            'confidence_pct':         75.0 if abo_ok else 85.0,
            'confidence_label':       "Fallback (ABO-only)" ,
            'is_abo_compatible':      bool(abo_ok),
            'survival_probability_pct': 0.0,
            'survival_model_name':    'N/A (fallback)',
            'model_accuracy_pct':     0,
            'precision_pct':          0,
            'recall_pct':             0,
            'f1_score_pct':           0,
            'roc_auc_pct':            0,
            'cv_mean_accuracy_pct':   0,
            'mucai_score':            0,
            'mucai_details':          {},
            'metrics':                {'error': str(e)},
        }

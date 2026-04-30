"""
AgriAI — ML Model Training Pipeline
Trains ensemble voting classifier using RandomForest + XGBoost + GradientBoosting
on the Kaggle Crop Recommendation Dataset.
"""
import os
import sys
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.ensemble import (
    RandomForestClassifier,
    GradientBoostingClassifier,
    VotingClassifier
)
from xgboost import XGBClassifier
from sklearn.metrics import classification_report, accuracy_score, confusion_matrix
import joblib
import warnings
warnings.filterwarnings('ignore')

from config import Config


def generate_synthetic_dataset():
    """
    Generate a synthetic Crop Recommendation dataset matching the Kaggle schema.
    This is used if the real dataset is not yet downloaded.
    22 crops with realistic parameter ranges.
    """
    np.random.seed(42)
    
    crop_params = {
        'rice':        {'N': (60, 100), 'P': (35, 65), 'K': (35, 55), 'temp': (20, 28), 'hum': (80, 95), 'ph': (5.0, 7.0), 'rain': (180, 260)},
        'maize':       {'N': (60, 100), 'P': (35, 65), 'K': (15, 35), 'temp': (18, 28), 'hum': (55, 75), 'ph': (5.5, 7.5), 'rain': (60, 110)},
        'chickpea':    {'N': (15, 45), 'P': (55, 80), 'K': (75, 85), 'temp': (17, 22), 'hum': (14, 20), 'ph': (6.0, 8.0), 'rain': (60, 90)},
        'kidneybeans': {'N': (15, 35), 'P': (55, 75), 'K': (15, 30), 'temp': (15, 22), 'hum': (18, 25), 'ph': (5.5, 7.5), 'rain': (60, 110)},
        'pigeonpeas':  {'N': (15, 40), 'P': (55, 75), 'K': (15, 30), 'temp': (18, 36), 'hum': (30, 70), 'ph': (4.5, 7.5), 'rain': (120, 160)},
        'mothbeans':   {'N': (15, 35), 'P': (40, 65), 'K': (15, 30), 'temp': (24, 32), 'hum': (40, 65), 'ph': (3.5, 9.0), 'rain': (30, 60)},
        'mungbean':    {'N': (15, 35), 'P': (40, 65), 'K': (15, 25), 'temp': (27, 32), 'hum': (80, 92), 'ph': (6.0, 7.5), 'rain': (30, 55)},
        'blackgram':   {'N': (25, 50), 'P': (55, 75), 'K': (15, 25), 'temp': (25, 35), 'hum': (60, 75), 'ph': (6.0, 8.0), 'rain': (60, 80)},
        'lentil':      {'N': (10, 30), 'P': (55, 80), 'K': (15, 25), 'temp': (18, 28), 'hum': (20, 50), 'ph': (6.0, 9.0), 'rain': (35, 50)},
        'pomegranate': {'N': (15, 35), 'P': (5, 20), 'K': (35, 45), 'temp': (18, 25), 'hum': (85, 95), 'ph': (5.5, 7.5), 'rain': (100, 120)},
        'banana':      {'N': (80, 120), 'P': (70, 95), 'K': (45, 55), 'temp': (25, 32), 'hum': (75, 85), 'ph': (5.5, 7.0), 'rain': (90, 120)},
        'mango':       {'N': (15, 35), 'P': (15, 35), 'K': (25, 40), 'temp': (27, 36), 'hum': (45, 65), 'ph': (5.5, 7.5), 'rain': (90, 110)},
        'grapes':      {'N': (15, 35), 'P': (120, 145), 'K': (195, 210), 'temp': (8, 15), 'hum': (78, 85), 'ph': (5.5, 7.0), 'rain': (60, 75)},
        'watermelon':  {'N': (80, 110), 'P': (5, 20), 'K': (45, 55), 'temp': (24, 28), 'hum': (82, 92), 'ph': (6.0, 7.0), 'rain': (40, 55)},
        'muskmelon':   {'N': (80, 110), 'P': (5, 18), 'K': (45, 55), 'temp': (27, 31), 'hum': (90, 95), 'ph': (6.0, 7.5), 'rain': (20, 30)},
        'apple':       {'N': (15, 35), 'P': (120, 140), 'K': (195, 210), 'temp': (21, 25), 'hum': (90, 95), 'ph': (5.5, 6.5), 'rain': (100, 125)},
        'orange':      {'N': (15, 30), 'P': (5, 18), 'K': (5, 15), 'temp': (10, 35), 'hum': (90, 95), 'ph': (6.5, 8.0), 'rain': (100, 115)},
        'papaya':      {'N': (35, 65), 'P': (45, 65), 'K': (45, 55), 'temp': (22, 37), 'hum': (90, 95), 'ph': (6.0, 7.0), 'rain': (130, 160)},
        'coconut':     {'N': (15, 30), 'P': (5, 15), 'K': (25, 35), 'temp': (25, 30), 'hum': (93, 98), 'ph': (5.5, 6.5), 'rain': (140, 175)},
        'cotton':      {'N': (100, 140), 'P': (40, 65), 'K': (15, 25), 'temp': (23, 28), 'hum': (75, 85), 'ph': (6.0, 8.0), 'rain': (60, 100)},
        'jute':        {'N': (60, 100), 'P': (35, 55), 'K': (35, 45), 'temp': (23, 28), 'hum': (78, 88), 'ph': (6.0, 7.5), 'rain': (150, 180)},
        'coffee':      {'N': (80, 120), 'P': (15, 30), 'K': (25, 35), 'temp': (23, 28), 'hum': (55, 70), 'ph': (6.0, 7.0), 'rain': (140, 175)},
    }

    records = []
    samples_per_crop = 100

    for crop, params in crop_params.items():
        for _ in range(samples_per_crop):
            n = np.random.uniform(*params['N'])
            p = np.random.uniform(*params['P'])
            k = np.random.uniform(*params['K'])
            temp = np.random.uniform(*params['temp'])
            hum = np.random.uniform(*params['hum'])
            ph = np.random.uniform(*params['ph'])
            rain = np.random.uniform(*params['rain'])
            records.append([n, p, k, temp, hum, ph, rain, crop])

    df = pd.DataFrame(records, columns=['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall', 'label'])
    return df


def train():
    """Train the ensemble model and save artifacts."""
    print("=" * 60)
    print("🌱 AgriAI — ML Model Training Pipeline")
    print("=" * 60)

    # ── Load Data ──
    if os.path.exists(Config.DATA_PATH):
        print(f"\n[1/6] Loading dataset from {Config.DATA_PATH}")
        df = pd.read_csv(Config.DATA_PATH)
    else:
        print(f"\n[1/6] Dataset not found at {Config.DATA_PATH}")
        print("       Generating synthetic dataset...")
        df = generate_synthetic_dataset()
        os.makedirs(os.path.dirname(Config.DATA_PATH), exist_ok=True)
        df.to_csv(Config.DATA_PATH, index=False)
        print(f"       Saved synthetic dataset to {Config.DATA_PATH}")

    print(f"       Dataset shape: {df.shape}")
    print(f"       Crops: {df['label'].nunique()} unique classes")
    print(f"       Samples per crop: ~{len(df) // df['label'].nunique()}")

    # ── Add moisture feature ──
    print("\n[2/6] Feature engineering...")
    if 'moisture' not in df.columns:
        # Synthesize moisture from humidity + rainfall
        df['moisture'] = (df['humidity'] * 0.4 + df['rainfall'] * 0.15).clip(0, 100)
        noise = np.random.normal(0, 3, len(df))
        df['moisture'] = (df['moisture'] + noise).clip(0, 100)
    
    features = ['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall', 'moisture']
    X = df[features].values
    y = df['label'].values

    print(f"       Features: {features}")
    print(f"       X shape: {X.shape}")

    # ── Encode + Scale ──
    print("\n[3/6] Encoding labels and scaling features...")
    le = LabelEncoder()
    y_encoded = le.fit_transform(y)

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # ── Split ──
    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded
    )
    print(f"       Train: {X_train.shape[0]}, Test: {X_test.shape[0]}")

    # ── Train Individual Models ──
    print("\n[4/6] Training ensemble models...")

    rf = RandomForestClassifier(
        n_estimators=200,
        max_depth=20,
        min_samples_split=5,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    )
    print("       → RandomForest (200 trees)...", end=" ")
    rf.fit(X_train, y_train)
    rf_acc = accuracy_score(y_test, rf.predict(X_test))
    print(f"Accuracy: {rf_acc:.4f}")

    xgb = XGBClassifier(
        n_estimators=200,
        max_depth=10,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        eval_metric='mlogloss',
        verbosity=0
    )
    print("       → XGBoost (200 rounds)...", end=" ")
    xgb.fit(X_train, y_train)
    xgb_acc = accuracy_score(y_test, xgb.predict(X_test))
    print(f"Accuracy: {xgb_acc:.4f}")

    gb = GradientBoostingClassifier(
        n_estimators=200,
        max_depth=8,
        learning_rate=0.1,
        subsample=0.8,
        random_state=42
    )
    print("       → GradientBoosting (200 rounds)...", end=" ")
    gb.fit(X_train, y_train)
    gb_acc = accuracy_score(y_test, gb.predict(X_test))
    print(f"Accuracy: {gb_acc:.4f}")

    # ── Ensemble Voting ──
    print("\n[5/6] Building VotingClassifier (soft voting)...")
    ensemble = VotingClassifier(
        estimators=[
            ('rf', rf),
            ('xgb', xgb),
            ('gb', gb)
        ],
        voting='soft',
        weights=[1, 1.2, 1]  # Slightly favor XGBoost
    )
    ensemble.fit(X_train, y_train)
    ensemble_acc = accuracy_score(y_test, ensemble.predict(X_test))
    print(f"       Ensemble Accuracy: {ensemble_acc:.4f}")

    # Cross-validation
    cv_scores = cross_val_score(ensemble, X_scaled, y_encoded, cv=5, scoring='accuracy')
    print(f"       5-Fold CV: {cv_scores.mean():.4f} (+/- {cv_scores.std():.4f})")

    # Classification report
    y_pred = ensemble.predict(X_test)
    print("\n       Classification Report:")
    print(classification_report(y_test, y_pred, target_names=le.classes_))

    # ── Save Models ──
    print("[6/6] Saving model artifacts...")
    os.makedirs(os.path.dirname(Config.MODEL_PATH), exist_ok=True)

    joblib.dump(ensemble, Config.MODEL_PATH)
    joblib.dump(scaler, Config.SCALER_PATH)
    joblib.dump(le, Config.ENCODER_PATH)

    print(f"       → Model: {Config.MODEL_PATH}")
    print(f"       → Scaler: {Config.SCALER_PATH}")
    print(f"       → Encoder: {Config.ENCODER_PATH}")

    print("\n" + "=" * 60)
    print("✅ Training Complete!")
    print(f"   Best Accuracy: {ensemble_acc:.4f}")
    print(f"   CV Score: {cv_scores.mean():.4f}")
    print(f"   Classes: {list(le.classes_)}")
    print("=" * 60)

    return ensemble_acc


if __name__ == '__main__':
    train()

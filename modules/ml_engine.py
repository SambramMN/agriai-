"""
AgriAI — ML Prediction Engine
Loads trained ensemble model and provides predictions, scoring, and AI explanations.
"""
import numpy as np
import joblib
import os
from config import Config
from modules.crop_intelligence import CROP_DB


class MLEngine:
    """Machine Learning prediction engine with ensemble voting."""

    def __init__(self):
        self.model = None
        self.scaler = None
        self.encoder = None
        self.load_error = None
        self._load_models()

    def _load_models(self):
        """Load trained model, scaler, and encoder."""
        try:
            if os.path.exists(Config.MODEL_PATH):
                self.model = joblib.load(Config.MODEL_PATH)
                self.scaler = joblib.load(Config.SCALER_PATH)
                self.encoder = joblib.load(Config.ENCODER_PATH)
                # Force single-threaded inference for serverless environments without /dev/shm
                if hasattr(self.model, 'n_jobs'):
                    self.model.n_jobs = 1
                for est in getattr(self.model, 'estimators_', []):
                    if hasattr(est, 'n_jobs'):
                        est.n_jobs = 1
                print("[ML] Models loaded successfully.")
            else:
                self.load_error = f"Model file not found at {Config.MODEL_PATH}"
                print("[ML] WARNING: Model files not found. Run train_model.py first.")
        except Exception as e:
            self.load_error = str(e)
            print(f"[ML] Error loading models: {e}")

    def predict(self, inputs):
        """
        Run full prediction pipeline.
        inputs: dict with keys: N, P, K, temperature, humidity, ph, rainfall, moisture
        Returns: dict with all predictions, scores, and explanations.
        """
        if self.model is None:
            detail = f" ({self.load_error})" if self.load_error else ""
            return {'error': f'Model not loaded. Run train_model.py first.{detail}'}

        # Prepare features
        features = np.array([[
            inputs['N'], inputs['P'], inputs['K'],
            inputs['temperature'], inputs['humidity'],
            inputs['ph'], inputs['rainfall'], inputs['moisture']
        ]])

        # Scale
        features_scaled = self.scaler.transform(features)

        # Predict probabilities
        probas = self.model.predict_proba(features_scaled)[0]
        top3_indices = np.argsort(probas)[::-1][:3]

        top3_crops = []
        for idx in top3_indices:
            crop_name = self.encoder.classes_[idx]
            confidence = round(float(probas[idx]) * 100, 1)
            top3_crops.append({
                'crop': crop_name,
                'confidence': confidence
            })

        predicted_crop = top3_crops[0]['crop']
        confidence = top3_crops[0]['confidence']

        # Calculate derived scores
        soil_score = self._calculate_soil_score(inputs)
        yield_level = self._calculate_yield_level(inputs, predicted_crop)
        risk_level = self._calculate_risk_level(inputs, predicted_crop, confidence)
        ai_explanation = self._generate_explanation(inputs, predicted_crop, top3_crops, soil_score, risk_level)

        return {
            'predicted_crop': predicted_crop,
            'confidence': confidence,
            'top3_crops': top3_crops,
            'yield_level': yield_level,
            'risk_level': risk_level,
            'soil_score': soil_score,
            'ai_explanation': ai_explanation,
        }

    def _calculate_soil_score(self, inputs):
        """
        Calculate Soil Health Score (0-100) based on NPK, pH, and moisture.
        """
        n, p, k = inputs['N'], inputs['P'], inputs['K']
        ph = inputs['ph']
        moisture = inputs['moisture']

        # NPK score (each max 20 points)
        n_score = min(n / 140 * 20, 20)
        p_score = min(p / 145 * 20, 20)
        k_score = min(k / 205 * 20, 20)

        # pH score (max 20 points) — optimal is 6.0-7.5
        if 6.0 <= ph <= 7.5:
            ph_score = 20
        elif 5.0 <= ph < 6.0 or 7.5 < ph <= 8.5:
            ph_score = 12
        else:
            ph_score = 5

        # Moisture score (max 20 points) — optimal is 40-70%
        if 40 <= moisture <= 70:
            moisture_score = 20
        elif 25 <= moisture < 40 or 70 < moisture <= 85:
            moisture_score = 12
        else:
            moisture_score = 5

        total = n_score + p_score + k_score + ph_score + moisture_score
        return round(min(total, 100), 1)

    def _calculate_yield_level(self, inputs, crop):
        """Estimate yield level based on how well conditions match ideal ranges."""
        crop_info = CROP_DB.get(crop, {})
        if not crop_info:
            return 'Medium'

        ideal_ph = crop_info.get('ideal_ph', [6.0, 7.5])
        ideal_temp = crop_info.get('ideal_temp', [20, 30])
        ideal_rain = crop_info.get('ideal_rainfall', [80, 150])

        score = 0
        # pH match
        if ideal_ph[0] <= inputs['ph'] <= ideal_ph[1]:
            score += 1
        # Temperature match
        if ideal_temp[0] <= inputs['temperature'] <= ideal_temp[1]:
            score += 1
        # Rainfall match
        if ideal_rain[0] <= inputs['rainfall'] <= ideal_rain[1]:
            score += 1

        if score >= 3:
            return 'High'
        elif score >= 2:
            return 'Medium'
        else:
            return 'Low'

    def _calculate_risk_level(self, inputs, crop, confidence):
        """Assess farming risk based on prediction confidence and conditions."""
        risk_score = 0

        # Low confidence increases risk
        if confidence < 40:
            risk_score += 3
        elif confidence < 60:
            risk_score += 2
        elif confidence < 75:
            risk_score += 1

        # Extreme pH
        if inputs['ph'] < 4.5 or inputs['ph'] > 9.0:
            risk_score += 2
        elif inputs['ph'] < 5.0 or inputs['ph'] > 8.5:
            risk_score += 1

        # Very low moisture
        if inputs['moisture'] < 20:
            risk_score += 2
        elif inputs['moisture'] < 30:
            risk_score += 1

        # Extreme temperature
        if inputs['temperature'] > 40 or inputs['temperature'] < 5:
            risk_score += 2
        elif inputs['temperature'] > 35 or inputs['temperature'] < 10:
            risk_score += 1

        # Low nutrients
        if inputs['N'] < 10 and inputs['P'] < 10 and inputs['K'] < 10:
            risk_score += 2

        if risk_score >= 5:
            return 'High'
        elif risk_score >= 3:
            return 'Moderate'
        else:
            return 'Low'

    def _generate_explanation(self, inputs, crop, top3, soil_score, risk_level):
        """Generate AI explanation text for the prediction."""
        explanations = []

        explanations.append(
            f"Based on the soil and environmental analysis, **{crop.title()}** is the most suitable crop "
            f"with a confidence of {top3[0]['confidence']}%."
        )

        # Soil analysis
        if soil_score >= 75:
            explanations.append(f"Your soil health score is excellent ({soil_score}/100), indicating well-balanced nutrients and conditions.")
        elif soil_score >= 50:
            explanations.append(f"Your soil health score is moderate ({soil_score}/100). Some improvements in nutrient levels could enhance yield.")
        else:
            explanations.append(f"Your soil health score is low ({soil_score}/100). Significant soil amendment is recommended before planting.")

        # NPK analysis
        n, p, k = inputs['N'], inputs['P'], inputs['K']
        low_nutrients = []
        if n < 30: low_nutrients.append('Nitrogen (N)')
        if p < 30: low_nutrients.append('Phosphorus (P)')
        if k < 20: low_nutrients.append('Potassium (K)')

        if low_nutrients:
            explanations.append(f"Low levels detected in: {', '.join(low_nutrients)}. Fertilizer supplementation is recommended.")
        else:
            explanations.append("Nutrient levels (N, P, K) are adequate for healthy crop growth.")

        # pH
        crop_info = CROP_DB.get(crop, {})
        ideal_ph = crop_info.get('ideal_ph', [6.0, 7.5])
        if ideal_ph[0] <= inputs['ph'] <= ideal_ph[1]:
            explanations.append(f"Soil pH ({inputs['ph']}) is within the ideal range ({ideal_ph[0]}-{ideal_ph[1]}) for {crop.title()}.")
        else:
            explanations.append(f"Soil pH ({inputs['ph']}) is outside the ideal range ({ideal_ph[0]}-{ideal_ph[1]}) for {crop.title()}. Consider soil pH adjustment.")

        # Risk
        if risk_level == 'High':
            explanations.append("⚠️ High risk detected. Environmental conditions deviate significantly from ideal parameters. Monitor closely and consider protective measures.")
        elif risk_level == 'Moderate':
            explanations.append("Moderate risk level. Some conditions are sub-optimal but manageable with proper care.")
        else:
            explanations.append("Low risk profile. Conditions are favorable for successful cultivation.")

        # Alternative crops
        if len(top3) > 1:
            alts = [f"{c['crop'].title()} ({c['confidence']}%)" for c in top3[1:]]
            explanations.append(f"Alternative recommendations: {', '.join(alts)}.")

        return ' '.join(explanations)


# Singleton instance
_engine = None

def get_engine():
    global _engine
    if _engine is None:
        _engine = MLEngine()
    return _engine

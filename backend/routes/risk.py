# backend/routes/risk.py
# ============================================================
# GET /api/flood-risk?lat=22.57&lon=88.36
# Returns 0–100 risk score with 3-component breakdown
# ============================================================

from flask import Blueprint, request, jsonify, current_app
from backend.risk_algorithm import compute_risk_score

bp = Blueprint("risk", __name__)


@bp.route("/api/flood-risk", methods=["GET"])
def flood_risk():
    # ── Validate input ────────────────────────────────────────
    try:
        lat = float(request.args.get("lat"))
        lon = float(request.args.get("lon"))
        mode = request.args.get("mode", "current")
        years_ahead = int(request.args.get("years_ahead", 1))
    except (TypeError, ValueError):
        return jsonify({
            "error": "Missing or invalid parameters",
            "required": "lat (float) and lon (float)",
            "example": "/api/flood-risk?lat=22.57&lon=88.36&mode=future&years_ahead=1",
        }), 400

    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return jsonify({"error": "Coordinates out of range"}), 400

    # ── Get utilities from app config ─────────────────────────
    elev_lookup = current_app.config["ELEV_LOOKUP"]
    dist_lookup = current_app.config["DIST_LOOKUP"]
    rain_lookup = current_app.config["RAIN_LOOKUP"]
    sat_lookup  = current_app.config.get("SAT_LOOKUP")
    clay_lookup = current_app.config.get("CLAY_LOOKUP")
    model_reg   = current_app.config["MODEL_REGRESSION"]
    model_clf   = current_app.config["MODEL_CLASSIFIER"]
    model_wb    = current_app.config["MODEL_WB"]
    enc_wb      = current_app.config["ENCODERS_WB"]

    # ── Compute risk score ────────────────────────────────────
    try:
        result = compute_risk_score(
            lat, lon, elev_lookup, rain_lookup, dist_lookup, sat_lookup, clay_lookup, mode, years_ahead
        )
    except Exception as e:
        return jsonify({"error": f"Risk computation failed: {str(e)}"}), 500

    # ── WB sub-model (only for West Bengal locations) ─────────
    wb_prediction = None
    if result.get("state") == "West Bengal":
        try:
            from datetime import datetime
            import numpy as np

            district = result["district"]
            month    = datetime.now().month
            year     = datetime.now().year

            le_dist = enc_wb["district_encoder"]
            feat_cols = enc_wb["feature_cols"]

            # Build feature vector for WB model
            centroids = enc_wb.get("district_centroids", {})
            wlat, wlon = centroids.get(district, (lat, lon))

            lag = result.get("lag_features", {})
            if not lag:
                lag = {k: 0.0 for k in [
                    "rain_lag_t1","rain_lag_t3","rain_lag_t7",
                    "rain_sum_3d","rain_sum_7d","rain_sum_14d"
                ]}

            try:
                dist_enc = le_dist.transform([district])[0]
            except ValueError:
                dist_enc = 0

            feat_dict = {
                "district_enc": dist_enc,
                "year":         year,
                "month":        month,
                "elevation":    result["elevation_m"],
                "dfsi_score":   (dist_lookup.get(lat, lon) or {}).get("dfsi") or 8.0,
                **lag,
            }

            X_wb = np.array([[feat_dict.get(f, 0) for f in feat_cols]])
            pred = int(model_wb.predict(X_wb)[0])
            prob = float(model_wb.predict_proba(X_wb)[0][1])

            # --- SHAP BREAKDOWN ---
            explainer = current_app.config.get("EXPLAINER_WB")
            shap_breakdown = {}
            if explainer:
                from backend.risk_algorithm import get_shap_breakdown
                shap_breakdown = get_shap_breakdown(explainer, X_wb, feat_cols)

            wb_prediction = {
                "flood_predicted": pred,
                "flood_probability": round(prob, 3),
                "district": district,
                "month": month,
                **shap_breakdown
            }

        except Exception as e:
            print(f"WB model prediction failed: {e}")

    if wb_prediction:
        result["wb_district_prediction"] = wb_prediction
        
        # Overwrite the heuristic breakdown with SHAP values
        if "terrain_score" in wb_prediction:
            result["terrain_score"] = wb_prediction["terrain_score"]
            result["hydro_score"] = wb_prediction["hydro_score"]
            result["atm_score"] = wb_prediction["atm_score"]
            result["is_model_derived"] = True

    # ── Pan-India sub-model (for non-WB locations) ────────────
    elif result.get("state") != "West Bengal":
        try:
            import numpy as np
            
            feat_cols = [
                "MonsoonIntensity", "TopographyDrainage", "RiverManagement", 
                "Deforestation", "Urbanization", "ClimateChange", "DamsQuality", 
                "Siltation", "AgriculturalPractices", "Encroachments", 
                "IneffectiveDisasterPreparedness", "DrainageSystems", 
                "CoastalVulnerability", "Landslides", "Watersheds", 
                "DeterioratingInfrastructure", "PopulationScore", "WetlandLoss", 
                "InadequatePlanning", "PoliticalFactors"
            ]
            
            elev = result.get("elevation_m", 100)
            dfsi = (dist_lookup.get(lat, lon) or {}).get("dfsi") or 5.0
            
            feat_values = []
            for col in feat_cols:
                if col == "TopographyDrainage":
                    feat_values.append(max(1, 10 - int(elev / 200))) # basic heuristic mapping
                elif col == "IneffectiveDisasterPreparedness":
                    feat_values.append(int(dfsi))
                elif col == "MonsoonIntensity":
                    # basic heuristic mapping based on rainfall
                    feat_values.append(min(10, max(1, int(result.get("current_rain_mm", 0) / 10))))
                else:
                    feat_values.append(5) # Baseline default
                    
            X_reg = np.array([feat_values])
            
            pred_prob = model_reg.predict(X_reg)[0]
            # Prob is 0-1. Convert to 0-100 risk score
            pan_india_risk = min(100, max(0, round(float(pred_prob) * 100)))
            
            # --- SHAP BREAKDOWN ---
            explainer_reg = current_app.config.get("EXPLAINER_REG")
            shap_breakdown = {}
            if explainer_reg:
                from backend.risk_algorithm import get_shap_breakdown
                shap_breakdown = get_shap_breakdown(explainer_reg, X_reg, feat_cols)
                
            pan_india_prediction = {
                "flood_probability": float(pred_prob),
                "flood_risk_score": pan_india_risk,
                **shap_breakdown
            }
            
            result["pan_india_prediction"] = pan_india_prediction
            
            if "terrain_score" in pan_india_prediction:
                result["terrain_score"] = pan_india_prediction["terrain_score"]
                result["hydro_score"] = pan_india_prediction["hydro_score"]
                result["atm_score"] = pan_india_prediction["atm_score"]
                result["is_model_derived"] = True
                result["risk_score"] = pan_india_risk
                
                from backend.risk_algorithm import score_to_label, score_to_alert
                result["risk_label"] = score_to_label(pan_india_risk)
                result["alert_message"] = score_to_alert(pan_india_risk, result["risk_label"])
                
        except Exception as e:
            print(f"Pan-India Regression prediction failed: {e}")

    return jsonify(result), 200

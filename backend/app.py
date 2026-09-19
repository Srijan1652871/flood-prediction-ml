# backend/app.py
# ============================================================
# Main Flask application entry point.
# Run: python backend/app.py
# ============================================================

import os
import sys
import time

# Add project root so all imports work
sys.path.insert(0, os.path.abspath("."))

from flask import Flask, jsonify
from flask_cors import CORS
import joblib

from backend.config import Config


def create_app():
    frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'frontend', 'dist'))
    app = Flask(__name__, static_folder=frontend_dir, static_url_path='/')
    CORS(app)   # allows frontend (different port) to call backend

    @app.route('/')
    def index():
        return app.send_static_file('index.html')

    # ── Validate config ───────────────────────────────────────
    print("\n" + "=" * 55)
    print("FLOOD PREDICTION BACKEND — Starting up")
    print("=" * 55)
    Config.validate()

    # ── Load ML models (once at startup) ─────────────────────
    print("\nLoading ML models...")
    t0 = time.time()

    app.config["MODEL_REGRESSION"] = joblib.load(Config.MODEL_REGRESSION)
    app.config["MODEL_CLASSIFIER"] = joblib.load(Config.MODEL_CLASSIFIER)
    app.config["MODEL_WB"]         = joblib.load(Config.MODEL_WB)
    app.config["ENCODERS_CLF"]     = joblib.load(Config.ENCODERS_CLF)
    app.config["ENCODERS_WB"]      = joblib.load(Config.ENCODERS_WB)

    try:
        import shap
        app.config["EXPLAINER_WB"] = shap.TreeExplainer(app.config["MODEL_WB"])
        app.config["EXPLAINER_REG"] = shap.TreeExplainer(app.config["MODEL_REGRESSION"])
    except Exception as e:
        print(f"  [WARN] SHAP Explainer failed: {e}")
        app.config["EXPLAINER_WB"] = None
        app.config["EXPLAINER_REG"] = None

    print(f"  [OK] Models loaded in {time.time()-t0:.1f}s")

    # ── Load utility classes (once at startup) ────────────────
    print("Loading data utilities...")
    t1 = time.time()

    from backend.utils.elevation_lookup import ElevationLookup
    from backend.utils.district_lookup  import DistrictLookup
    from backend.utils.rainfall_lookup  import RainfallLookup
    from backend.utils.satellite_lookup import SatelliteLookup
    from backend.utils.clay_lookup import ClayLookup

    app.config["ELEV_LOOKUP"] = ElevationLookup(Config.DEM_PATH)
    app.config["DIST_LOOKUP"] = DistrictLookup()
    app.config["RAIN_LOOKUP"] = RainfallLookup()
    app.config["SAT_LOOKUP"]  = SatelliteLookup()
    app.config["CLAY_LOOKUP"] = ClayLookup()

    print(f"  [OK] Utilities loaded in {time.time()-t1:.1f}s")

    # ── Register route blueprints ─────────────────────────────
    from backend.routes.health        import bp as health_bp
    from backend.routes.risk          import bp as risk_bp
    from backend.routes.proneness     import bp as proneness_bp
    from backend.routes.image_process import bp as image_bp

    app.register_blueprint(health_bp)
    app.register_blueprint(risk_bp)
    app.register_blueprint(proneness_bp)
    app.register_blueprint(image_bp)

    print("\n[OK] All routes registered:")
    print("  GET  /api/health")
    print("  GET  /api/flood-risk?lat=&lon=")
    print("  GET  /api/flood-proneness?lat=&lon=")
    print("  POST /api/image-process")
    print("  GET  /api/wb-geojson/<year>/<month>")
    print("  GET  /api/rainfall-history?lat=&lon=")

    # ── Generic error handlers ────────────────────────────────
    @app.errorhandler(400)
    def bad_request(e):
        return jsonify({"error": "Bad request", "message": str(e)}), 400

    @app.errorhandler(500)
    def server_error(e):
        return jsonify({"error": "Server error", "message": str(e)}), 500

    return app


if __name__ == "__main__":
    app = create_app()
    print(f"\n{'='*55}")
    print(f"Server running at http://127.0.0.1:{Config.FLASK_PORT}")
    print(f"{'='*55}\n")
    app.run(
        host  = "0.0.0.0",
        port  = Config.FLASK_PORT,
        debug = Config.FLASK_DEBUG,
    )
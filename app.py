from flask import Flask
from flask_cors import CORS

from routes.auth_routes import auth_bp
from routes.claims_routes import claims_bp
from routes.voting_routes import voting_bp
from routes.admin_routes import admin_bp


def create_app():
    app = Flask(__name__)
    CORS(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(claims_bp)
    app.register_blueprint(voting_bp)
    app.register_blueprint(admin_bp)

    @app.route("/")
    def home():
        return "DefraudChain AI Backend is running!"

    return app


app = create_app()

if __name__ == "__main__":
    print("✅ DefraudChain backend starting...")
    app.run(debug=True, port=5000)

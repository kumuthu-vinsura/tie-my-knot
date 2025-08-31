# This file initializes the Flask app and registers blueprints
from flask import Flask

def create_app():
    app = Flask(__name__)
    app.config.from_object('config.Config')
    # Register blueprints
    from app.seating.routes import seating_bp
    app.register_blueprint(seating_bp)
    return app

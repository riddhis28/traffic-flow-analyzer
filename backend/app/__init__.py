import os


def create_app(config=None):
    # Imports live here so the pure-math modules (app.mathematics, app.algorithms,
    # app.services) can be imported and tested without Flask or SQLAlchemy installed.
    from flask import Flask
    from flask_cors import CORS
    from .extensions import db

    app = Flask(__name__)
    base = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "database"))
    os.makedirs(base, exist_ok=True)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(base, "traffic.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    if config:
        app.config.update(config)
    CORS(app)
    db.init_app(app)
    from .routes.api import bp
    app.register_blueprint(bp)
    with app.app_context():
        from . import models  # noqa: F401  (register tables)
        db.create_all()
    return app

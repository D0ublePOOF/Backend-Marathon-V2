from __future__ import annotations

import os
from flask import Flask

from app.db import close_db, init_db
from app.routes.articles import bp as articles_bp
from app.routes.batch_admin import bp as batch_bp
from app.routes.health import bp as health_bp
from app.routes.press import bp as press_bp


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY="legacy-cms-dev-key",
        DATABASE=os.environ.get("CMS_DB_PATH", os.path.join(app.instance_path, "editorial.sqlite")),
    )
    if test_config:
        app.config.update(test_config)

    app.teardown_appcontext(close_db)
    app.register_blueprint(health_bp)
    app.register_blueprint(articles_bp)
    app.register_blueprint(batch_bp)
    app.register_blueprint(press_bp)

    os.makedirs(app.instance_path, exist_ok=True)
    with app.app_context():
        init_db()
    return app

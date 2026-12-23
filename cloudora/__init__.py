from flask import Flask, jsonify

from cloudora.config import get_config
from cloudora.extensions import db, migrate


def create_app(config_object=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_object or get_config())

    db.init_app(app)
    migrate.init_app(app, db)

    from cloudora.models import Device, StoredFile, StorageConnection, TelegramIdentity, TransferJob, User, VirtualFolder
    from cloudora.api import api_blueprint

    app.register_blueprint(api_blueprint, url_prefix="/api/v1")

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"success": False, "error": {"code": "NOT_FOUND", "message": "The requested resource was not found."}}), 404

    @app.errorhandler(500)
    def internal_error(_error):
        db.session.rollback()
        app.logger.exception("Unhandled application error")
        return jsonify({"success": False, "error": {"code": "INTERNAL_SERVER_ERROR", "message": "An unexpected error occurred."}}), 500

    return app

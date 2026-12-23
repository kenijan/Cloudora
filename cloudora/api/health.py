from flask import jsonify

from cloudora.api import api_blueprint


@api_blueprint.get("/health")
def health_check():
    return jsonify({"success": True, "data": {"service": "cloudora-api", "status": "healthy", "api_version": "v1"}}), 200

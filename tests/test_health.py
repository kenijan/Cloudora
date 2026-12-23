def test_health_endpoint_returns_versioned_success_response(client):
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["success"] is True
    assert payload["data"]["service"] == "cloudora-api"
    assert payload["data"]["api_version"] == "v1"

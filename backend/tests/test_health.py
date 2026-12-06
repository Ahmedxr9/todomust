async def test_health(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "up"}


async def test_openapi_document(client):
    response = await client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert "/api/v1/auth/login" in schema["paths"]
    assert "/api/v1/tasks" in schema["paths"]
    assert "/api/v1/analytics/summary" in schema["paths"]
    assert "/api/v1/reports/tasks" in schema["paths"]
    assert "/api/v1/contact" in schema["paths"]

from fastapi.testclient import TestClient

from app.main import app


def test_local_react_interface_can_call_the_api() -> None:
    client = TestClient(app)

    response = client.options(
        "/api/v1/me/context",
        headers={
            "Origin": "http://127.0.0.1:5173",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"

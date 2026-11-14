from fastapi.testclient import TestClient

from tts_inference.contracts import ModelID
from tts_inference.gateway import create_gateway
from tts_inference.mock import MockDispatcher


def test_gateway_default_catalog_enables_every_model_in_offline_mode():
    client = TestClient(create_gateway(MockDispatcher(), client_keys={
        "tester": "local-demo-key-of-32-plus-characters"}))
    response = client.get("/v1/models", headers={
        "Authorization": "Bearer local-demo-key-of-32-plus-characters"})
    assert response.status_code == 200
    rows = response.json()["data"]
    assert {row["id"] for row in rows} == {model.value for model in ModelID}
    assert all(row["enabled"] is True for row in rows)

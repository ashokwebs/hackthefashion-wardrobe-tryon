from fastapi.testclient import TestClient

from fitcheck_studio.server import app
from fitcheck_studio.tryon import recommend_fit_and_size


def test_size_recommendation_and_return_risk():
    fit = recommend_fit_and_size(chest_cm=98, garment_id="linen_overshirt_olive", fit_pref="regular")
    assert fit["recommended_size"] in {"M", "L"}
    assert fit["return_risk"] in {"LOW", "MEDIUM", "HIGH"}


def test_tryon_endpoint_generates_preview():
    client = TestClient(app)
    r = client.post("/api/tryon", data={"garment_id": "tailored_blazer_navy", "chest_cm": "96", "fit_pref": "regular"})
    assert r.status_code == 200
    body = r.json()
    assert body["preview_data_uri"].startswith("data:image/png;base64,")
    assert body["fit_analysis"]["garment"] == "Structured Navy Blazer"

"""Phase 4-5 tests: Gemini analyzer, demo fallback, error handling, and user-isolated history."""

import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from models import AnalysisHistory
from services.gemini_service import validate_and_normalize_analysis
from tests.conftest import extract_csrf_token, signup_and_login


def test_analyzer_validation_and_demo_fallback(app, client):
    signup_and_login(client, name="Maya Lin", email="maya@example.com", password="Password123!")

    page = client.get("/analyzer")
    assert page.status_code == 200
    assert b"Demo Mode Active" in page.data
    csrf = extract_csrf_token(page.data)

    # Too short
    res_short = client.post(
        "/api/analyze",
        json={"original_prompt": "", "ai_response": "Too short"},
        headers={"X-CSRFToken": csrf},
    )
    assert res_short.status_code == 400

    # Exceeds max response length
    res_long = client.post(
        "/api/analyze",
        json={"original_prompt": "", "ai_response": "A" * 5001},
        headers={"X-CSRFToken": csrf},
    )
    assert res_long.status_code == 400

    # Valid demo request
    res_ok = client.post(
        "/api/analyze",
        json={
            "original_prompt": "How effective is vertical farming?",
            "ai_response": (
                "Urban vertical farming always reduces water usage by 99.4% according to the "
                "2024 Global Hydroponics Accord, and every city uses it."
            ),
        },
        headers={"X-CSRFToken": csrf},
    )
    assert res_ok.status_code == 200
    data = res_ok.get_json()
    assert data["analysis_mode"] == "demo"
    assert data["analysis"]["overall_assessment"] in {
        "Needs verification",
        "Some claims require verification",
        "No obvious issues detected",
    }
    assert len(data["analysis"]["potential_issues"]) >= 1

    # Saved to history
    with app.app_context():
        assert AnalysisHistory.query.count() == 1


def test_gemini_live_success_mocked(app, client):
    app.config["GEMINI_API_KEY"] = "fake-test-key-not-real"
    signup_and_login(client, name="Rohan Nair", email="rohan@example.com", password="Password123!")

    page = client.get("/analyzer")
    assert b"Live Gemini Configured" in page.data
    csrf = extract_csrf_token(page.data)

    mock_json = json.dumps(
        {
            "overall_assessment": "Some claims require verification",
            "summary": "One quantitative claim needs verification against official records.",
            "potential_issues": [
                {
                    "claim": "Solar panels always pay back within 6 months.",
                    "issue_type": "Overconfident language",
                    "explanation": "Payback depends on sunlight, local tariffs, and installation costs.",
                    "uncertainty": "Unverified — varies by region",
                    "verification_method": "Compare with regional energy agency calculators.",
                }
            ],
            "unsupported_claims": ["Solar panels always pay back within 6 months."],
            "statements_to_verify": ["Average payback period in your local region."],
            "missing_context": ["Electricity rates and financing costs are omitted."],
            "suggested_verification_steps": ["Check local utility net-metering terms."],
            "general_warning": "AI analysis may contain errors and does not prove truth.",
        }
    )

    mock_client_instance = MagicMock()
    mock_client_instance.models.generate_content.return_value = SimpleNamespace(text=mock_json)

    with patch("services.gemini_service.genai.Client", return_value=mock_client_instance):
        res = client.post(
            "/api/analyze",
            json={
                "original_prompt": "Do solar panels pay back quickly?",
                "ai_response": "Solar panels always pay back within 6 months for every homeowner.",
            },
            headers={"X-CSRFToken": csrf},
        )

    assert res.status_code == 200
    payload = res.get_json()
    assert payload["analysis_mode"] == "live"
    assert payload["analysis"]["overall_assessment"] == "Some claims require verification"


def test_gemini_malformed_json_and_timeout_do_not_fake_results(app, client):
    app.config["GEMINI_API_KEY"] = "fake-test-key-not-real"
    signup_and_login(client, name="Elena Gomez", email="elena@example.com", password="Password123!")
    csrf = extract_csrf_token(client.get("/analyzer").data)

    # Malformed JSON from Gemini
    bad_client = MagicMock()
    bad_client.models.generate_content.return_value = SimpleNamespace(text="not-valid-json{{{")
    with patch("services.gemini_service.genai.Client", return_value=bad_client):
        res_bad = client.post(
            "/api/analyze",
            json={"original_prompt": "", "ai_response": "This is a sample response with enough length to pass."},
            headers={"X-CSRFToken": csrf},
        )
    assert res_bad.status_code == 502
    assert "unexpected response format" in res_bad.get_json()["error"].lower()

    # Timeout from Gemini
    timeout_client = MagicMock()
    timeout_client.models.generate_content.side_effect = TimeoutError("timed out")
    with patch("services.gemini_service.genai.Client", return_value=timeout_client):
        res_to = client.post(
            "/api/analyze",
            json={"original_prompt": "", "ai_response": "This is another sample response with enough length to pass."},
            headers={"X-CSRFToken": csrf},
        )
    assert res_to.status_code == 504
    assert "timed out" in res_to.get_json()["error"].lower()

    # Neither failed live request should have saved a record
    with app.app_context():
        assert AnalysisHistory.query.count() == 0


def test_validate_and_normalize_handles_missing_fields():
    normalized = validate_and_normalize_analysis({"overall_assessment": "100% True!"})
    assert normalized["overall_assessment"] == "No obvious issues detected"
    assert isinstance(normalized["suggested_verification_steps"], list)
    assert len(normalized["suggested_verification_steps"]) >= 1


def test_history_isolation_search_and_delete(app, client):
    # User A creates an analysis
    signup_and_login(client, name="User A", email="usera@example.com", password="Password123!")
    csrf_a = extract_csrf_token(client.get("/analyzer").data)
    res_a = client.post(
        "/api/analyze",
        json={
            "original_prompt": "Vertical farming question",
            "ai_response": "Vertical farms always save 99% water according to a 2024 study.",
        },
        headers={"X-CSRFToken": csrf_a},
    )
    analysis_id = res_a.get_json()["analysis_id"]

    # User A can view and filter it
    hist_a = client.get("/history?q=Vertical")
    assert hist_a.status_code == 200
    assert b"Vertical farms always save" in hist_a.data
    assert client.get(f"/history/{analysis_id}").status_code == 200

    # Logout User A
    client.post("/logout", data={"csrf_token": extract_csrf_token(hist_a.data)})

    # User B signs up and logs in
    signup_and_login(client, name="User B", email="userb@example.com", password="Password123!")

    # User B cannot see User A's analysis in list, detail, or delete
    hist_b = client.get("/history")
    assert hist_b.status_code == 200
    assert b"Your analysis history is empty" in hist_b.data
    assert client.get(f"/history/{analysis_id}").status_code == 404

    csrf_b = extract_csrf_token(hist_b.data)
    res_del_other = client.post(f"/history/{analysis_id}/delete", data={"csrf_token": csrf_b})
    assert res_del_other.status_code == 404

    # Logout User B, log back in as User A, and test individual + delete-all
    client.post("/logout", data={"csrf_token": csrf_b})
    login_page = client.get("/login")
    client.post(
        "/login",
        data={
            "csrf_token": extract_csrf_token(login_page.data),
            "email": "usera@example.com",
            "password": "Password123!",
        },
    )

    # Create a second record for User A
    csrf_a2 = extract_csrf_token(client.get("/analyzer").data)
    res_a2 = client.post(
        "/api/analyze",
        json={"original_prompt": "", "ai_response": "Electric cars never require battery replacement before 50 years."},
        headers={"X-CSRFToken": csrf_a2},
    )
    analysis_id_2 = res_a2.get_json()["analysis_id"]

    # Delete first record
    hist_a2 = client.get("/history")
    csrf_hist = extract_csrf_token(hist_a2.data)
    res_del_1 = client.post(f"/history/{analysis_id}/delete", data={"csrf_token": csrf_hist}, follow_redirects=True)
    assert res_del_1.status_code == 200
    assert client.get(f"/history/{analysis_id}").status_code == 404
    assert client.get(f"/history/{analysis_id_2}").status_code == 200

    # Delete all without confirmation box should not delete
    res_del_all_no = client.post("/history/delete-all", data={"csrf_token": csrf_hist}, follow_redirects=True)
    assert b"confirmation box" in res_del_all_no.data
    assert client.get(f"/history/{analysis_id_2}").status_code == 200

    # Delete all with confirmation
    res_del_all_yes = client.post(
        "/history/delete-all",
        data={"csrf_token": csrf_hist, "confirm_delete": "yes"},
        follow_redirects=True,
    )
    assert res_del_all_yes.status_code == 200
    assert b"Your analysis history is empty" in res_del_all_yes.data

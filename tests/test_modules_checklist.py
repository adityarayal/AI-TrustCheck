"""Phase 6 tests: Bias Detector, Privacy Guide, Verification Checklist, and Learning Progress."""

from tests.conftest import extract_csrf_token, signup_and_login
from utils.helpers import CHECKLIST_ITEMS


def test_bias_and_privacy_pages_render(client):
    signup_and_login(client, name="Priya Verma", email="priya@example.com", password="Password123!")

    res_bias = client.get("/bias-detector")
    assert res_bias.status_code == 200
    assert b"Gender Bias in Recruitment" in res_bias.data
    assert b"Cultural Bias in Recommendations" in res_bias.data
    assert b"Age Bias in Workplace Decisions" in res_bias.data
    assert b"Socioeconomic Bias in Educational Opportunities" in res_bias.data
    assert b"Fictional Educational Example" in res_bias.data

    res_privacy = client.get("/privacy-guide")
    assert res_privacy.status_code == 200
    assert b"What Data AI TrustCheck Sends to Google Gemini" in res_privacy.data
    assert b"Fairness" in res_privacy.data
    assert b"Accountability" in res_privacy.data


def test_checklist_save_restore_reset_and_user_isolation(client):
    # User 1 checks 3 items
    signup_and_login(client, name="User One", email="one@example.com", password="Password123!")
    page1 = client.get("/checklist")
    assert page1.status_code == 200
    csrf1 = extract_csrf_token(page1.data)

    selected = [CHECKLIST_ITEMS[0]["id"], CHECKLIST_ITEMS[1]["id"], "unknown_ignored_id"]
    res_save = client.post(
        "/api/checklist",
        json={"completed_items": selected},
        headers={"X-CSRFToken": csrf1},
    )
    assert res_save.status_code == 200
    data = res_save.get_json()
    assert data["completed_count"] == 2
    assert data["progress_pct"] == 25

    # Reload checklist and verify restored
    page1_reload = client.get("/checklist")
    assert b"2/8" in page1_reload.data
    assert b'<span id="checklist-percent-label">25</span>%' in page1_reload.data

    # Dashboard reflects checklist progress too
    dash1 = client.get("/dashboard")
    assert b"2 of 8 checks completed" in dash1.data

    # Reset checklist
    res_reset = client.post(
        "/api/checklist",
        json={"completed_items": []},
        headers={"X-CSRFToken": csrf1},
    )
    assert res_reset.status_code == 200
    assert res_reset.get_json()["completed_count"] == 0

    # Complete all 8 items and check learning progress sync
    all_ids = [item["id"] for item in CHECKLIST_ITEMS]
    res_all = client.post(
        "/api/checklist",
        json={"completed_items": all_ids},
        headers={"X-CSRFToken": csrf1},
    )
    assert res_all.status_code == 200
    assert res_all.get_json()["progress_pct"] == 100

    # Logout User 1 -> Login User 2 -> User 2 starts at 0/8
    client.post("/logout", data={"csrf_token": csrf1})
    signup_and_login(client, name="User Two", email="two@example.com", password="Password123!")
    page2 = client.get("/checklist")
    assert b"0/8" in page2.data


def test_learning_progress_quiz_save_and_validation(client):
    signup_and_login(client, name="Alex Kim", email="alex@example.com", password="Password123!")
    csrf = extract_csrf_token(client.get("/bias-detector").data)

    res_bad = client.post(
        "/api/learning-progress",
        json={"module_key": "invalid_mod", "score": 1, "total": 4},
        headers={"X-CSRFToken": csrf},
    )
    assert res_bad.status_code == 400

    res_ok = client.post(
        "/api/learning-progress",
        json={"module_key": "bias_quiz", "completed": True, "score": 3, "total": 4},
        headers={"X-CSRFToken": csrf},
    )
    assert res_ok.status_code == 200
    assert res_ok.get_json()["score"] == 3

    dash = client.get("/dashboard")
    assert b"1 of 3 modules completed" in dash.data

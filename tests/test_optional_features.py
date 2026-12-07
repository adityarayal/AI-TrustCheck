"""Phase 7 tests: PDF export, profile updates, and account deletion."""

from models import AnalysisHistory, ChecklistProgress, LearningProgress, User
from tests.conftest import extract_csrf_token, signup_and_login


def test_pdf_export_and_ownership(client):
    signup_and_login(client, name="PDF User", email="pdf@example.com", password="Password123!")
    csrf = extract_csrf_token(client.get("/analyzer").data)
    res_analyze = client.post(
        "/api/analyze",
        json={
            "original_prompt": "Test prompt",
            "ai_response": "AI tools always guarantee 100% accuracy in 2025 reports.",
        },
        headers={"X-CSRFToken": csrf},
    )
    analysis_id = res_analyze.get_json()["analysis_id"]

    res_pdf = client.get(f"/history/{analysis_id}/pdf")
    assert res_pdf.status_code == 200
    assert res_pdf.mimetype == "application/pdf"
    assert res_pdf.data.startswith(b"%PDF-")

    # Another user cannot export it
    client.post("/logout", data={"csrf_token": csrf})
    signup_and_login(client, name="Other User", email="other@example.com", password="Password123!")
    assert client.get(f"/history/{analysis_id}/pdf").status_code == 404


def test_profile_update_and_account_deletion(app, client):
    signup_and_login(client, name="Taylor Reed", email="taylor@example.com", password="OldPassword123!")

    # Create an analysis and checklist record so we can verify cascade deletion
    csrf = extract_csrf_token(client.get("/analyzer").data)
    client.post(
        "/api/analyze",
        json={"original_prompt": "", "ai_response": "Sample text with enough characters to save cleanly."},
        headers={"X-CSRFToken": csrf},
    )
    client.post(
        "/api/checklist",
        json={"completed_items": ["check_factual_claims"]},
        headers={"X-CSRFToken": csrf},
    )

    profile_page = client.get("/profile")
    assert profile_page.status_code == 200
    csrf_prof = extract_csrf_token(profile_page.data)

    # Update name
    res_name = client.post(
        "/profile",
        data={"csrf_token": csrf_prof, "action": "update_name", "name": "Taylor J. Reed"},
        follow_redirects=True,
    )
    assert res_name.status_code == 200
    assert b"Taylor J. Reed" in res_name.data

    # Update password
    res_pw = client.post(
        "/profile",
        data={
            "csrf_token": csrf_prof,
            "action": "update_password",
            "current_password": "OldPassword123!",
            "new_password": "NewPassword456!",
            "confirm_new_password": "NewPassword456!",
        },
        follow_redirects=True,
    )
    assert res_pw.status_code == 200
    assert b"Password updated successfully" in res_pw.data

    # Delete account with wrong password fails
    res_del_bad = client.post(
        "/profile/delete",
        data={
            "csrf_token": csrf_prof,
            "password": "WrongPassword!",
            "confirm_account_delete": "yes",
        },
    )
    assert res_del_bad.status_code == 400

    # Delete account with correct new password succeeds and cascades data
    res_del_ok = client.post(
        "/profile/delete",
        data={
            "csrf_token": csrf_prof,
            "password": "NewPassword456!",
            "confirm_account_delete": "yes",
        },
        follow_redirects=False,
    )
    assert res_del_ok.status_code == 302
    assert "/login" in res_del_ok.headers["Location"]

    with app.app_context():
        assert User.query.filter_by(email="taylor@example.com").first() is None
        assert AnalysisHistory.query.count() == 0
        assert ChecklistProgress.query.count() == 0
        assert LearningProgress.query.count() == 0

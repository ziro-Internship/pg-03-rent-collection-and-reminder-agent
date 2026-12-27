from fastapi.testclient import TestClient

from app.api import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"ok": True}


def test_chat_and_approve():
    response = client.post(
        "/chat",
        json={
            "thread_id": "api-day11-approve",
            "message": "send Asha: meeting at 5",
        },
    )

    assert response.status_code == 200

    result = response.json()
    pending = result["pending_action"]

    assert pending["name"] == "send_message"
    assert pending["id"]

    approval = client.post(
        "/approve",
        json={
            "thread_id": "api-day11-approve",
            "action_id": pending["id"],
            "approve": True,
        },
    )

    assert approval.status_code == 200
    assert "(demo) message to Asha" in approval.json()["reply"]


def test_approval_rejects_wrong_action_id():
    client.post(
        "/chat",
        json={
            "thread_id": "api-day11-wrong-id",
            "message": "send Ravi: Rent reminder",
        },
    )

    response = client.post(
        "/approve",
        json={
            "thread_id": "api-day11-wrong-id",
            "action_id": "wrong-action-id",
            "approve": True,
        },
    )

    assert response.status_code == 409


def test_approval_rejects_when_no_action_is_pending():
    response = client.post(
        "/approve",
        json={
            "thread_id": "api-day11-no-pending",
            "action_id": "some-action",
            "approve": True,
        },
    )

    assert response.status_code == 409
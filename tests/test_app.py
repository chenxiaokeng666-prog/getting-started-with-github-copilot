from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture
def client():
    with TestClient(app, follow_redirects=False) as test_client:
        yield test_client


@pytest.fixture
def test_activity():
    name = "Test Activity"
    original = activities.get(name)
    activities[name] = {
        "description": "Activity used by the API tests",
        "schedule": "Fridays, 3:00 PM - 4:00 PM",
        "max_participants": 10,
        "participants": [],
    }

    yield name

    if original is None:
        activities.pop(name, None)
    else:
        activities[name] = original


def test_root_redirects_to_static_app(client):
    # Arrange
    expected_location = "/static/index.html"

    # Act
    response = client.get("/")

    # Assert
    assert response.status_code == 307
    assert response.headers["location"] == expected_location


def test_get_activities_returns_activity_data_without_caching(client, test_activity):
    # Arrange
    expected_description = "Activity used by the API tests"

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.json()[test_activity]["description"] == expected_description
    assert response.json()[test_activity]["participants"] == []


def test_signup_adds_participant(client, test_activity):
    # Arrange
    email = "student@example.edu"
    activity_path = quote(test_activity, safe="")

    # Act
    response = client.post(
        f"/activities/{activity_path}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 200
    assert response.json() == {
        "message": f"Signed up {email} for {test_activity}"
    }
    assert client.get("/activities").json()[test_activity]["participants"] == [email]


def test_signup_rejects_duplicate_participant(client, test_activity):
    # Arrange
    email = "student@example.edu"
    activities[test_activity]["participants"].append(email)
    activity_path = quote(test_activity, safe="")

    # Act
    response = client.post(
        f"/activities/{activity_path}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 400
    assert response.json()["detail"] == "Student already signed up for this activity"
    assert activities[test_activity]["participants"] == [email]


def test_signup_rejects_unknown_activity(client):
    # Arrange
    activity_path = quote("Unknown Activity", safe="")

    # Act
    response = client.post(
        f"/activities/{activity_path}/signup",
        params={"email": "student@example.edu"},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_removes_participant(client, test_activity):
    # Arrange
    email = "student@example.edu"
    other_email = "other@example.edu"
    activities[test_activity]["participants"] = [email, other_email, email]
    activity_path = quote(test_activity, safe="")

    # Act
    response = client.delete(
        f"/activities/{activity_path}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 200
    assert response.json() == {
        "message": f"Unregistered {email} from {test_activity}"
    }
    assert activities[test_activity]["participants"] == [other_email]


def test_unregister_rejects_unregistered_participant(client, test_activity):
    # Arrange
    activity_path = quote(test_activity, safe="")

    # Act
    response = client.delete(
        f"/activities/{activity_path}/signup",
        params={"email": "student@example.edu"},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"


def test_unregister_rejects_unknown_activity(client):
    # Arrange
    activity_path = quote("Unknown Activity", safe="")

    # Act
    response = client.delete(
        f"/activities/{activity_path}/signup",
        params={"email": "student@example.edu"},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"

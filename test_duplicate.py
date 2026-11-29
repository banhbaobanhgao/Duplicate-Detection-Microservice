
import requests
import json

BASE_URL = "http://localhost:5003"

EXISTING_RECORDS = [
    {"id": 1, "name": "Santal 33", "brand": "Le Labo"},
    {"id": 2, "name": "Santal33", "brand": "Le Labo"},
    {"id": 3, "name": "Beach Walk", "brand": "Maison Margiela"}
]

COMPARE_FIELDS = ["name", "brand"]


def send_request(test_name, new_record, existing_records,
                 compare_fields, threshold=85):
    print("\n--- " + test_name + " ---")

    request_body = {
        "new_record": new_record,
        "existing_records": existing_records,
        "compare_fields": compare_fields,
        "threshold": threshold
    }

    response = requests.post(
        f"{BASE_URL}/check-duplicates",
        json=request_body,
        timeout=5
    )

    print("Status code:", response.status_code)
    print("Response:", json.dumps(response.json(), indent=2))

    return response


def test_exact_duplicate():
    response = send_request(
        "Test 1: Exact Duplicate",
        {"name": "Santal 33", "brand": "Le Labo"},
        EXISTING_RECORDS,
        COMPARE_FIELDS
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["duplicate_found"] is True
    assert len(data["exact_duplicates"]) == 1
    assert data["exact_duplicates"][0]["record"]["id"] == 1
    assert data["exact_duplicates"][0]["similarity"] == 100


def test_likely_duplicate():
    response = send_request(
        "Test 2: Likely Duplicate",
        {"name": "Santal 33", "brand": "Le Labo"},
        [EXISTING_RECORDS[1]],
        COMPARE_FIELDS
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert len(data["exact_duplicates"]) == 0
    assert len(data["likely_duplicates"]) == 1
    assert data["likely_duplicates"][0]["similarity"] >= 85


def test_no_duplicates():
    response = send_request(
        "Test 3: No Duplicates",
        {"name": "Black Opium", "brand": "YSL"},
        EXISTING_RECORDS,
        COMPARE_FIELDS
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["duplicate_found"] is False
    assert data["exact_duplicates"] == []
    assert data["likely_duplicates"] == []


def test_case_insensitive():
    response = send_request(
        "Test 4: Case-Insensitive Detection",
        {"name": "  santal 33  ", "brand": "LE LABO"},
        EXISTING_RECORDS,
        COMPARE_FIELDS
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert len(data["exact_duplicates"]) == 1


def test_configurable_threshold():
    new_record = {"name": "Santal 33", "brand": "Le Labo"}
    records = [EXISTING_RECORDS[1]]

    low_response = send_request(
        "Test 5A: Threshold at 85%",
        new_record, records, COMPARE_FIELDS, 85
    )

    high_response = send_request(
        "Test 5B: Threshold at 99%",
        new_record, records, COMPARE_FIELDS, 99
    )

    assert low_response.status_code == 200
    assert high_response.status_code == 200
    assert len(low_response.json()["data"]["likely_duplicates"]) == 1
    assert len(high_response.json()["data"]["likely_duplicates"]) == 0


def test_invalid_request():
    response = send_request(
        "Test 6: Invalid Threshold",
        {"name": "Santal 33", "brand": "Le Labo"},
        EXISTING_RECORDS,
        COMPARE_FIELDS,
        150
    )

    assert response.status_code == 400
    assert response.json()["status"] == "error"


def test_empty_collection():
    response = send_request(
        "Test 7: Empty Collection",
        {"name": "Santal 33", "brand": "Le Labo"},
        [],
        COMPARE_FIELDS
    )

    assert response.status_code == 200
    assert response.json()["data"]["duplicate_found"] is False


def test_generic_data():
    flights = [
        {"flight": "AA101", "destination": "Seattle"},
        {"flight": "DL202", "destination": "Boston"}
    ]

    response = send_request(
        "Test 8: Reusability with Flight Data",
        {"flight": "AA101", "destination": "Seattle"},
        flights,
        ["flight", "destination"]
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert len(data["exact_duplicates"]) == 1
    assert data["exact_duplicates"][0]["record"]["flight"] == "AA101"


if __name__ == "__main__":
    test_exact_duplicate()
    test_likely_duplicate()
    test_no_duplicates()
    test_case_insensitive()
    test_configurable_threshold()
    test_invalid_request()
    test_empty_collection()
    test_generic_data()

    print("\nAll tests passed successfully!")
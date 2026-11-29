
from flask import Flask, request, jsonify
from difflib import SequenceMatcher

app = Flask(__name__)

DEFAULT_THRESHOLD = 85


def normalize(value):
    return str(value).strip().lower()


# Calculate the average similarity across the selected fields
def calculate_similarity(new_record, existing_record, compare_fields):
    scores = []

    for field in compare_fields:
        if field not in new_record or field not in existing_record:
            scores.append(0)
            continue

        new_value = normalize(new_record[field])
        existing_value = normalize(existing_record[field])

        score = SequenceMatcher(None, new_value, existing_value).ratio()
        scores.append(score)

    return (sum(scores) / len(scores)) * 100


def is_exact_duplicate(new_record, existing_record, compare_fields):
    return all(
        field in new_record
        and field in existing_record
        and normalize(new_record[field]) == normalize(existing_record[field])
        for field in compare_fields
    )


# Separate exact duplicates from likely duplicates
def find_duplicates(new_record, existing_records, compare_fields, threshold):
    exact_duplicates = []
    likely_duplicates = []

    for record in existing_records:
        if is_exact_duplicate(new_record, record, compare_fields):
            exact_duplicates.append({
                "record": record,
                "similarity": 100.0
            })
        else:
            score = calculate_similarity(new_record, record, compare_fields)

            if score >= threshold:
                likely_duplicates.append({
                    "record": record,
                    "similarity": round(score, 2)
                })

    likely_duplicates.sort(
        key=lambda match: match["similarity"],
        reverse=True
    )

    return exact_duplicates, likely_duplicates


def validate_records(data):
    if not isinstance(data.get("new_record"), dict):
        return "'new_record' must be a JSON object."

    records = data.get("existing_records")

    if not isinstance(records, list):
        return "'existing_records' must be a list."

    if not all(isinstance(record, dict) for record in records):
        return "Each existing record must be a JSON object."

    return None


def validate_fields(data):
    fields = data.get("compare_fields")

    if not isinstance(fields, list) or not fields:
        return "'compare_fields' must be a non-empty list."

    if not all(isinstance(field, str) and field.strip() for field in fields):
        return "Each comparison field must be a non-empty string."

    if len(fields) != len(set(fields)):
        return "Comparison fields must not contain duplicates."

    if not all(field in data["new_record"] for field in fields):
        return "All comparison fields must exist in the new record."

    return None


def validate_threshold(data):
    threshold = data.get("threshold", DEFAULT_THRESHOLD)

    if isinstance(threshold, bool):
        return "'threshold' must be a number."

    if not isinstance(threshold, (int, float)):
        return "'threshold' must be a number."

    if not 0 < threshold <= 100:
        return "'threshold' must be greater than 0 and at most 100."

    return None


def validate_request(data):
    if not isinstance(data, dict):
        return "Request must contain a JSON object."

    return (
        validate_records(data)
        or validate_fields(data)
        or validate_threshold(data)
    )


def build_response(exact_duplicates, likely_duplicates):
    duplicate_found = bool(exact_duplicates or likely_duplicates)

    return {
        "status": "success",
        "data": {
            "duplicate_found": duplicate_found,
            "exact_duplicates": exact_duplicates,
            "likely_duplicates": likely_duplicates
        },
        "errors": [],
        "message": "Duplicates found." if duplicate_found
        else "No duplicates found."
    }


@app.route("/check-duplicates", methods=["POST"])
def check_duplicates():
    data = request.get_json(silent=True)
    error = validate_request(data)

    if error:
        return jsonify({
            "status": "error",
            "data": {},
            "errors": [error]
        }), 400

    exact, likely = find_duplicates(
        data["new_record"],
        data["existing_records"],
        data["compare_fields"],
        data.get("threshold", DEFAULT_THRESHOLD)
    )

    return jsonify(build_response(exact, likely)), 200


if __name__ == "__main__":
    app.run(port=5003)
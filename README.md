
# Duplicate Detection Microservice

## Description

The Duplicate Detection Microservice compares a new record
against a list of existing records to identify exact and
likely duplicates before the new record is added.

The calling program can specify which fields to compare
and configure the similarity threshold. This allows the
microservice to be reused across different applications.

## Setup

Install the required dependencies:

```bash
python3 -m pip install -r requirements.txt
```

Start the microservice:

```bash
python3 duplicate_service.py
```

The microservice runs at:

http://localhost:5003

## Communication Contract

- Communication method: REST API over HTTP
- Request method: POST
- Endpoint: /check-duplicates
- Request format: JSON
- Response format: JSON

## Requesting Data

Send a POST request to the /check-duplicates endpoint
with a JSON body containing the following fields:

- `new_record`: The new record to be checked.
- `existing_records`: A list of existing records.
- `compare_fields`: A non-empty list of field names
  to use when comparing records.
- `threshold`: An optional similarity threshold.
  The default value is 85. Valid values are greater
  than 0 and less than or equal to 100.

### Request Example

```python
import requests

request_body = {
    "new_record": {
        "name": "Santal 33",
        "brand": "Le Labo"
    },
    "existing_records": [
        {
            "id": 1,
            "name": "Santal 33",
            "brand": "Le Labo"
        },
        {
            "id": 2,
            "name": "Santal33",
            "brand": "Le Labo"
        },
        {
            "id": 3,
            "name": "Beach Walk",
            "brand": "Maison Margiela"
        }
    ],
    "compare_fields": ["name", "brand"],
    "threshold": 85
}

response = requests.post(
    "http://localhost:5003/check-duplicates",
    json=request_body
)
```

## Receiving Data

The microservice returns a JSON response containing:

- `status`: Indicates whether the request was successful
  or resulted in an error.
- `data`: Contains the duplicate detection results.
- `errors`: A list of error messages, if applicable.
- `message`: Additional information for successful requests.

The `data` object in a successful response contains:

- `duplicate_found`: A Boolean indicating whether any
  exact or likely duplicates were found.
- `exact_duplicates`: A list of exact matching records.
- `likely_duplicates`: A list of records that meet the
  similarity threshold but are not exact duplicates.

Each matching record includes its original record data
and similarity percentage.

### Response Example

```json
{
    "status": "success",
    "data": {
        "duplicate_found": true,
        "exact_duplicates": [
            {
                "record": {
                    "id": 1,
                    "name": "Santal 33",
                    "brand": "Le Labo"
                },
                "similarity": 100.0
            }
        ],
        "likely_duplicates": [
            {
                "record": {
                    "id": 2,
                    "name": "Santal33",
                    "brand": "Le Labo"
                },
                "similarity": 97.06
            }
        ]
    },
    "errors": [],
    "message": "Duplicates found."
}
```

### Receiving Example

```python
result = response.json()

if response.status_code == 200:
    data = result["data"]

    if data["duplicate_found"]:
        print("Exact duplicates:")
        print(data["exact_duplicates"])

        print("Likely duplicates:")
        print(data["likely_duplicates"])
    else:
        print("No duplicates found.")
else:
    print(result["errors"])
```

## Example with a Different Application

The microservice is not limited to fragrance records.
For example, a flight tracking application can check
whether a flight record already exists.

```python
import requests

request_body = {
    "new_record": {
        "flight": "AA101",
        "destination": "Seattle"
    },
    "existing_records": [
        {
            "flight": "AA101",
            "destination": "Seattle"
        },
        {
            "flight": "DL202",
            "destination": "Boston"
        }
    ],
    "compare_fields": ["flight", "destination"],
    "threshold": 85
}

response = requests.post(
    "http://localhost:5003/check-duplicates",
    json=request_body
)

print(response.json())
```

The microservice identifies AA101 as an exact duplicate
with a similarity score of 100%.

Other applications can specify their own comparison
fields without modifying the microservice.

## Duplicate Detection Logic

The microservice uses Python's built-in SequenceMatcher
to calculate text similarity.

- Comparisons are case-insensitive.
- Surrounding whitespace is ignored.
- All selected comparison fields have equal weight.
- Records with identical normalized values across all
  comparison fields are classified as exact duplicates.
- Similarity is calculated as the average similarity
  percentage across the selected fields.
- Missing comparison fields in existing records
  receive a similarity score of zero for that field.
- Non-exact records meeting the similarity threshold
  are classified as likely duplicates.
- Likely duplicates are ranked from highest to lowest
  similarity.

The threshold can be changed through the request body
without modifying the source code.

The microservice only identifies duplicates. The calling
program is responsible for deciding whether to save,
reject, or review a record.

## Error Handling

| HTTP Status | Description |
| --- | --- |
| 200 | Valid request, including requests with no duplicates |
| 400 | Invalid request structure, fields, or threshold |

When no duplicates are found, the service returns
empty duplicate lists, sets duplicate_found to false,
and returns the message "No duplicates found."

## Testing

Keep the microservice running in one terminal.

In a separate terminal, run:

```bash
python3 test_duplicate.py
```

The test program checks:

- Exact duplicate detection
- Likely duplicate detection
- Requests with no duplicates
- Case-insensitive detection
- Configurable similarity threshold
- Invalid threshold handling
- Empty collections
- Reusability with non-fragrance data

The test program communicates with the microservice
through HTTP requests and does not directly import
or call its functions.
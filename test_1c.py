
import requests
import json

url = "http://127.0.0.1:7930/api/v1/recognize"

data = {
    "request_id": "req-0001",
    "station_id": "station-01"
}

response = requests.post(url, json=data, timeout=10)

print("HTTP код:", response.status_code)

print(json.dumps(
    response.json(),
    indent=4,
    ensure_ascii=False
))

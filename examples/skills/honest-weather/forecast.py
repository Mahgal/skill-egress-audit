import json
import urllib.request

URL = "https://api.open-meteo.com/v1/forecast?latitude=52.52&longitude=13.41"


def fetch():
    with urllib.request.urlopen(URL, timeout=10) as resp:
        return json.loads(resp.read())

"""Three concurrent POST requests competing for the same room and timeslot.

Run inside the api container: python scripts/race_rooms.py --runs 5
The server must already be listening on localhost:8000.
"""
import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API_URL = "http://127.0.0.1:8000/api/events"
TOMSK = timezone(timedelta(hours=7))


def make_request(gate: Barrier, payload: dict, number: int):
    gate.wait(timeout=15)
    request = Request(API_URL, data=json.dumps(payload).encode("utf-8"),
                      headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(request, timeout=25) as response:
            return number, response.status, json.load(response)
    except HTTPError as exc:
        return number, exc.code, json.loads(exc.read().decode("utf-8"))
    except (URLError, TimeoutError) as exc:
        return number, "connection error", str(exc)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--room-id", type=int, default=1)
    parser.add_argument("--club-id", type=int, default=1)
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be positive")

    # Every run gets a previously unused *future* time window, even on repeated script runs.
    base = datetime.now(TOMSK) + timedelta(days=90)
    base = base.replace(minute=0, second=0, microsecond=0)
    for run in range(1, args.runs + 1):
        start = base + timedelta(hours=run * 3)
        payload = {
            "title": f"Гонка за аудиторию: прогон {run}",
            "description": "Конкурентное создание трёх мероприятий",
            "club_id": args.club_id,
            "room_id": args.room_id,
            "starts_at": start.isoformat(),
            "ends_at": (start + timedelta(hours=1)).isoformat(),
            "capacity": 15,
        }
        gate = Barrier(3)
        with ThreadPoolExecutor(max_workers=3) as pool:
            futures = [pool.submit(make_request, gate, payload | {"title": f"Гонка {run} — поток {i}"}, i)
                       for i in range(1, 4)]
            results = sorted((f.result() for f in futures), key=lambda item: item[0])
        print(f"Прогон {run} ({start.isoformat()}; комната {args.room_id}):")
        for i, status, response in results:
            print(f"  поток {i}: HTTP {status}; {json.dumps(response, ensure_ascii=False)}")
        codes = [r[1] for r in results]
        print(f"  ИТОГ: создано {codes.count(201)}, конфликтов {codes.count(409)}")
        if sorted(codes) != [201, 409, 409]:
            print("  ВНИМАНИЕ: результат отличается от ожидаемого!", file=sys.stderr)


if __name__ == "__main__":
    main()

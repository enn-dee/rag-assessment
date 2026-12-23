"""Hit every endpoint once — run while uvicorn is up."""

import os

os.environ.setdefault("ADMIN_KEY", "dev-admin-random-key-")

import requests

BASE = "http://localhost:8000"
ADMIN = {"X-Admin-Key": os.environ["ADMIN_KEY"]}


def main() -> None:
    print("health:", requests.get(f"{BASE}/health").json())

    r = requests.post(
        f"{BASE}/chat", json={"question": "How many days of annual leave do I get?"}
    )
    print("\nchat (leave):", r.json())

    r = requests.post(f"{BASE}/chat", json={"question": "What is the dress code?"})
    print("\nchat (low → ticket):", r.json())

    r = requests.post(f"{BASE}/chat", json={"question": "Please approve my leave"})
    print("\nchat (restricted):", r.json())

    r = requests.get(f"{BASE}/tickets")
    print(f"\ntickets (no auth): {r.status_code} {r.json()}")

    r = requests.get(f"{BASE}/tickets", headers=ADMIN)
    print(f"tickets (admin): {r.json()}")
    tickets = r.json()
    if tickets:
        tid = tickets[0]["id"]
        print(
            f"resolve ticket {tid}:",
            requests.post(f"{BASE}/tickets/{tid}/resolve", headers=ADMIN).json(),
        )


if __name__ == "__main__":
    main()

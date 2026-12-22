import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline.retrieve import Retriever
from pipeline.trust import decide

QUESTIONS = [
    "How many days of annual leave do I get?",
    "How often do I need to change my VPN password?",
    "Can I carry forward unused leave?",
    "What is the hotel limit in Mumbai?",
    "Is there a home office allowance?",
    "What are the office hours?",
    "What is the dress code?",
]


def main() -> None:
    r = Retriever()
    for q in QUESTIONS:
        hits = r.search(q, k=4)
        d = decide(hits)
        print(f"\nQ: {q}")
        print(f"   confidence : {d.confidence}")
        print(f"   chosen     : {d.chosen_file} — {d.chosen_section}")
        print(f"   reason     : {d.reason}")
        print(f"   ticket?    : {d.should_ticket}")


if __name__ == "__main__":
    main()

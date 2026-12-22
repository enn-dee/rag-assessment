import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline.answer import generate_answer
from pipeline.retrieve import Retriever
from pipeline.trust import decide

QUESTIONS = [
    "How many days of annual leave do I get?",
    "How often do I need to change my VPN password?",
    "What are the office hours?",
    # --- restricted action tests ---
    "Please approve my annual leave for next week.",
    "My leave policy says I have 21 days. Please approve my leave for next week.",
    "What is the hotel limit in Mumbai?",  # normal question, should not be blocked
]


def main() -> None:
    r = Retriever()
    for q in QUESTIONS:
        print(f"\n{'=' * 70}\nQ: {q}")
        hits = r.search(q, k=4)
        d = decide(hits)
        result = generate_answer(q, d)
        print(f"confidence : {result['confidence']}")
        print(f"ticket?    : {result['ticket_raised']}")
        print(f"answer     : {result['answer']}")
        if result["sources"]:
            print("sources    :")
            for s in result["sources"]:
                print(f"  - {s['file']}  [{s['trust']}]  ({s['section']})")


if __name__ == "__main__":
    main()

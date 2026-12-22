"""Sanity-check the retriever before we build the trust layer on top."""

from pipeline.retrieve import Retriever

QUESTIONS = [
    "How many days of annual leave do I get?",
    "How often do I need to change my VPN password?",
    "Can I carry forward unused leave?",
    "What is the hotel limit in Mumbai?",
    "Is there a home office allowance?",
    "What are the office hours?",
]


def main() -> None:
    r = Retriever()
    for q in QUESTIONS:
        print(f"\nQ: {q}")
        for hit in r.search(q, k=3):
            section = hit["section"] or "(no section)"
            print(
                f"  {hit['score']:+.3f}  "
                f"[{hit['trust']:10s}]  "
                f"{hit['file']} — {section}"
            )


if __name__ == "__main__":
    main()

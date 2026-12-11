import argparse
import asyncio

from .runtime import CATALOG, Unverified, ask


def main():
    parser = argparse.ArgumentParser(description="InsureIQ synthetic example assistant")
    parser.add_argument("question", nargs="?")
    parser.add_argument(
        "--gemini",
        action="store_true",
        help="Send one approved question to Gemini through ADK",
    )
    args = parser.parse_args()
    if not args.question:
        for i, item in enumerate(CATALOG.values(), 1):
            print(i, item.question)
        return
    question = args.question
    if (
        question.isascii()
        and question.isdecimal()
        and len(question) <= 2
        and 1 <= int(question) <= len(CATALOG)
    ):
        question = list(CATALOG.values())[int(question) - 1].question
    try:
        result = asyncio.run(
            asyncio.wait_for(ask(question, live=args.gemini), timeout=60)
        )
    except Unverified as exc:
        parser.error(str(exc))
    except Exception:  # noqa: BLE001 - never print provider errors or credentials
        parser.error("Assistant unavailable. No verified answer was returned.")
    print(result["answer"])
    if "source" in result:
        print(
            "Evidence",
            result["source"],
            "·",
            result["tool"],
            "·",
            "Gemini via ADK" if args.gemini else "offline",
        )


if __name__ == "__main__":
    main()

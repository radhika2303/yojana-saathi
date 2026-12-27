"""Terminal chat with the full workflow.

Usage:
    python -m workflow.chat --no-llm      # rule-based router and template answers
    python -m workflow.chat               # AI router and explainer (C14)
    python -m workflow.chat --no-llm --profile '{"age": 35, "occupation": "farmer"}'
    python -m workflow.chat --graph       # print the graph as a Mermaid diagram and exit
"""
import argparse
import json
import uuid

from workflow.graph import build_default_graph


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-llm", action="store_true", help="rule-based router, template answers")
    parser.add_argument("--profile", default=None, help="start with this profile (JSON), like the form gives")
    parser.add_argument("--graph", action="store_true", help="print the graph as Mermaid and exit")
    args = parser.parse_args()

    graph = build_default_graph(use_llm=not args.no_llm)
    if args.graph:
        print(graph.get_graph().draw_mermaid())
        return

    config = {"configurable": {"thread_id": uuid.uuid4().hex}}  # one thread = one conversation
    first_input = {"profile": json.loads(args.profile)} if args.profile else {}

    print("Yojana Saathi workflow. Empty line or 'exit' to quit.")
    while True:
        text = input("\nYou: ").strip()
        if not text or text.lower() in ("exit", "quit"):
            break
        result = graph.invoke({**first_input, "question": text}, config=config)
        first_input = {}  # the profile now lives in the saved state
        print(f"   [route: {result['intent']}]  profile: {result.get('profile', {})}")
        print("\nSaathi:", result["answer"])
        for source in result.get("sources", []):
            print(f"  [{source['number']}] {source['source']}, page {source['page']}")


if __name__ == "__main__":
    main()
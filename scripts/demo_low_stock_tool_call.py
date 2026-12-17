import json
import sys

from app.services.operations_assistant import answer_question


def main(question: str) -> None:
    run = answer_question(question)
    if run.tool_name is None:
        print("MODEL MESSAGE")
        print(run.answer)
        return

    print("MODEL TOOL CALL")
    print(run.tool_name, run.arguments_json)
    print("LOCAL TOOL RESULT")
    print(json.dumps(run.tool_result, ensure_ascii=False, indent=2))
    print("FINAL ANSWER")
    print(run.answer)
    for reference in run.references:
        print(
            f"Kaynak: Webhook #{reference.event_id} · {reference.topic} · "
            f"Kaynak kimliği: {reference.resource_id}"
        )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python -m scripts.demo_low_stock_tool_call "question"')
    main(sys.argv[1])

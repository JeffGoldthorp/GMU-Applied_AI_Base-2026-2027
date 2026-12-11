
import json
from pathlib import Path
from openai import OpenAI

from evaluate_phase3 import (
    QUESTIONS,
    generate_answer,
    retrieve_phase2,
    aggregate_contexts,
    build_prompt,
    wants_workflow_output,
    MODEL,
)

OUTPUT_DIR = Path("data/phase4_evaluation")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

BENCHMARK = QUESTIONS[:4] + [
    "What is the exact remaining battery life at a specific unnamed telecommunications facility?",
    "How many fiber optic cable cuts will occur at a specific telecommunications company next year?",
]


def save_json(filename, data):
    (OUTPUT_DIR / filename).write_text(
        json.dumps(data, indent=2, default=str),
        encoding="utf-8",
    )


def main():
    client = OpenAI()
    results = []

    for number, question in enumerate(BENCHMARK, start=1):

        print(f"\nEvaluating question {number}")
        print(question)

        contexts = retrieve_phase2(
            query=question,
            top_k=8,
            min_score=0.55,
        )

        save_json(f"contexts_{number}.json", contexts)

        record = {
            "question_number": number,
            "question": question,
            "expected_answer_type": (
                "supported" if number <= 4
                else "insufficient_evidence"
            ),
            "retrieved_contexts": len(contexts),
            "model": MODEL,
        }

        if not contexts:
            print("No supporting contexts retrieved.")
            record["status"] = "no_context"
            results.append(record)
            save_json("responses.json", results)
            continue

        agg = aggregate_contexts(contexts)
        workflow = wants_workflow_output(question)

        messages = build_prompt(
            query=question,
            contexts=contexts,
            agg=agg,
            workflow=workflow,
            prompt_mode="phase3",
        )

        print("Generating response...")

        record.update(generate_answer(client, messages))
        record["status"] = "generated"

        results.append(record)
        save_json("responses.json", results)

    print("\nPhase 4 response generation complete.")
    print(f"Results saved to {OUTPUT_DIR / 'responses.json'}")


if __name__ == "__main__":
    main()

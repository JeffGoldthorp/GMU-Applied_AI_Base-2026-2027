
import json
from pathlib import Path
from statistics import mean

DIR = Path("data/phase4_evaluation")

responses = json.loads(
    (DIR / "responses.json").read_text()
)

metrics = [
    "accuracy",
    "completeness",
    "citation_correctness",
    "grounding",
    "relevance",
]

generated = [
    r for r in responses
    if r["status"] == "generated"
]

matched = 0
total = 0

for r in generated:
    contexts = json.loads(
        (DIR / f"contexts_{r['question_number']}.json")
        .read_text()
    )

    for source in r["answer"].get("sources", []):
        total += 1

        if any(
            source["chunk_id"] == c["chunk_id"]
            and source["page_number"] == c["page_number"]
            and source["document_title"] == c["document_title"]
            for c in contexts
        ):
            matched += 1

results = {
    "questions": len(responses),
    "generated": len(generated),
    "citation_metadata_matches": matched,
    "total_citations": total,
    "citation_metadata_accuracy": (
        round(100 * matched / total, 2)
        if total else None
    ),
    "average_latency": round(
        mean(r["latency_seconds"] for r in generated), 2
    ),
    "average_input_tokens": round(
        mean(r["input_tokens"] for r in generated), 2
    ),
    "average_output_tokens": round(
        mean(r["output_tokens"] for r in generated), 2
    ),
}

reviewers = []

for reviewer in [1, 2]:
    path = DIR / f"reviewer_{reviewer}.json"

    if not path.exists():
        template = [
            {
                "question_number": r["question_number"],
                "previous_score": None,
                **{metric: None for metric in metrics},
                "unsupported_claims": None,
                "notes": "",
            }
            for r in generated
        ]

        path.write_text(json.dumps(template, indent=2))

    reviewers.append(json.loads(path.read_text()))

a, b = reviewers

def valid_score(value):
    return type(value) is int and 1 <= value <= 5

complete = (
    len(a) == len(b) == len(generated)
    and [r["question_number"] for r in a]
    == [r["question_number"] for r in b]
    == [r["question_number"] for r in generated]
    and all(
        valid_score(row.get(metric))
        for reviewer in reviewers
        for row in reviewer
        for metric in ["previous_score"] + metrics
    )
)

if complete:
    previous_difference = mean(
        abs(x["previous_score"] - y["previous_score"])
        for x, y in zip(a, b)
    )

    standardized_difference = mean(
        abs(
            mean(x[m] for m in metrics)
            - mean(y[m] for m in metrics)
        )
        for x, y in zip(a, b)
    )

    results["previous_reviewer_disagreement"] = round(
        previous_difference, 3
    )

    results["standardized_reviewer_disagreement"] = round(
        standardized_difference, 3
    )

    results["metric_averages"] = {
        m: round(
            mean(row[m] for reviewer in reviewers
                 for row in reviewer), 2
        )
        for m in metrics
    }

    if previous_difference > 0:
        results["disagreement_reduction_percent"] = round(
            100 * (
                previous_difference - standardized_difference
            ) / previous_difference, 2
        )

else:
    results["review_status"] = "Independent scoring pending"

(DIR / "results.json").write_text(
    json.dumps(results, indent=2)
)

print(json.dumps(results, indent=2))

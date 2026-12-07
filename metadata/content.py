import re


KEYWORDS = (
    "clearance rate",
    "benchmark",
    "reporting period",
    "fiscal year",
    "performance measure",
    "disposed",
    "pending",
    "incoming",
    "outgoing",
    "case age",
    "age of cases",
    "backlog",
    "methodology",
    "definition",
    "limitation",
    "data source",
    "reporting requirement"
)


def extract_content(page_text):

    text = str(page_text or "")

    segments = re.split(
        r"\n+|(?<=[.!?])\s+",
        text
    )

    relevant = []
    seen = set()

    for segment in segments:

        segment = " ".join(segment.split())

        if len(segment) < 30:
            continue

        if not any(
            keyword in segment.lower()
            for keyword in KEYWORDS
        ):
            continue

        if segment in seen:
            continue

        seen.add(segment)

        relevant.append(segment[:1500])

    return {
        "page_content": text[:50000],
        "relevant_content": relevant[:30],
        "content_length": len(text),
        "content_truncated": len(text) > 50000,
        "content_extraction_method": (
            "keyword_based_text_extraction"
        ),
        "content_limitations": [
            "Extracted from accessible HTML text.",
            "Embedded dashboards may require separate extraction.",
            "Extracted passages require semantic review."
        ]
    }

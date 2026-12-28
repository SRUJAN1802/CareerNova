
import re
import hashlib
from collections import Counter


def normalize_text(text):

    return re.sub(r"\s+", " ", text).strip()


def get_text_hash(text):

    return hashlib.sha256(
        text.encode("utf-8")
    ).hexdigest()


def find_original_span(resume_text, original):

    words = original.split()

    if not words:
        return None

    pattern = r"\s+".join(
        re.escape(word)
        for word in words
    )

    matches = list(
        re.finditer(pattern, resume_text)
    )

    # Reject missing or ambiguous source content
    if len(matches) != 1:
        return None

    return matches[0].span()


def extract_numbers(text):

    return Counter(
        re.findall(
            r"\d+(?:[.,]\d+)*%?",
            text
        )
    )


def validate_suggestions(resume_text, result):

    validated = []
    rejected = []

    for index, item in enumerate(
        result.get("suggestions", []),
        start=1
    ):

        suggestion = dict(item)

        suggestion["suggestion_id"] = index

        original = suggestion.get(
            "original_text", ""
        ).strip()

        revised = suggestion.get(
            "improved_text", ""
        ).strip()

        evidence = suggestion.get(
            "supporting_evidence", []
        )

        reasons = []

        if not original or not revised:

            reasons.append(
                "Original or improved text is empty."
            )

        span = find_original_span(
            resume_text,
            original
        )

        if span is None:

            reasons.append(
                "Original content is missing or ambiguous."
            )

        if normalize_text(original) == normalize_text(revised):

            reasons.append(
                "No meaningful modification detected."
            )

        if not evidence:

            reasons.append(
                "Supporting evidence is missing."
            )

        for quote in evidence:

            if (
                not quote.strip()
                or normalize_text(quote)
                not in normalize_text(resume_text)
            ):

                reasons.append(
                    "Supporting evidence was not found "
                    "in the original resume."
                )

                break

        original_numbers = extract_numbers(original)

        revised_numbers = extract_numbers(revised)

        if revised_numbers - original_numbers:

            reasons.append(
                "The rewrite introduces new numerical claims."
            )

        if reasons:

            suggestion["validation_errors"] = reasons

            rejected.append(suggestion)

        else:

            suggestion["start_position"] = span[0]

            suggestion["end_position"] = span[1]

            suggestion["validation_status"] = (
                "Source checks passed; human review required"
            )

            validated.append(suggestion)

    result["suggestions"] = validated

    result["rejected_suggestions"] = rejected

    result["total_suggestions"] = len(validated)

    result["total_rejected"] = len(rejected)

    result["source_hash"] = get_text_hash(resume_text)

    return result


def apply_approved_suggestions(
    resume_text,
    optimization,
    approved_ids,
    edited_suggestions=None
):

    if get_text_hash(resume_text) != optimization["source_hash"]:

        raise ValueError(
            "The original resume has changed. "
            "Generate a new optimization analysis."
        )

    edited_suggestions = edited_suggestions or {}

    available = {
        item["suggestion_id"]: item
        for item in optimization["suggestions"]
    }

    approved_ids = set(approved_ids)

    if not approved_ids.issubset(available):

        raise ValueError(
            "Unknown or rejected suggestion selected."
        )

    replacements = []

    for suggestion_id in approved_ids:

        item = available[suggestion_id]

        revised = edited_suggestions.get(
            suggestion_id,
            item["improved_text"]
        ).strip()

        if not revised:

            raise ValueError(
                f"Suggestion {suggestion_id} is empty."
            )

        if (
            extract_numbers(revised)
            - extract_numbers(item["original_text"])
        ):

            raise ValueError(
                f"Suggestion {suggestion_id} "
                "introduces new numerical claims."
            )

        replacements.append({
            "start": item["start_position"],
            "end": item["end_position"],
            "text": revised
        })

    replacements.sort(
        key=lambda item: item["start"]
    )

    # Prevent overlapping changes
    for index in range(1, len(replacements)):

        previous = replacements[index - 1]

        current = replacements[index]

        if current["start"] < previous["end"]:

            raise ValueError(
                "Approved suggestions overlap. "
                "Select only one overlapping suggestion."
            )

    optimized_text = resume_text

    # Replace from bottom to top to preserve offsets
    for item in reversed(replacements):

        optimized_text = (
            optimized_text[:item["start"]]
            + item["text"]
            + optimized_text[item["end"]:]
        )

    return optimized_text

import re
import unicodedata

from tools.math_schemas import MathTask
from tools.math_domain_guard import check_math_domain
from tools.math_isolation import execute_math_isolated


def normalize_text(value):

    if not isinstance(value, str):
        return ""

    text = unicodedata.normalize("NFKD", value)

    text = "".join(
        char for char in text
        if not unicodedata.combining(char)
    )

    text = text.casefold().strip()

    text = text.replace("’", "'")
    text = text.replace("–", "-")
    text = text.replace("—", "-")

    text = re.sub(r"\s+", " ", text)

    return text.rstrip(".!?").strip()


def normalize_math(value):

    if not isinstance(value, str):
        return ""

    return (
        value.strip()
        .replace("^", "**")
        .replace("×", "*")
        .replace("÷", "/")
        .replace("−", "-")
        .replace(",", ".")
    )


def math_equivalent(expected, predicted):

    if not isinstance(expected, str):
        return False

    if not isinstance(predicted, str):
        return False

    expected = normalize_math(expected)
    predicted = normalize_math(predicted)

    if not expected or not predicted:
        return False

    if len(expected) > 140 or len(predicted) > 140:
        return False

    expression = f"({expected})-({predicted})"

    if len(expression) > 300:
        return False

    for value in (expected, predicted, expression):

        if not check_math_domain(value).allowed:
            return False

    try:

        task = MathTask(
            operation="simplify",
            expression=expression
        )

        execution = execute_math_isolated(task)

        return (
            execution.status == "success"
            and execution.result is not None
            and execution.result.status == "success"
            and execution.result.result == "0"
        )

    except (ValueError, TypeError):

        return False


def is_numeric_answer(value):

    if not isinstance(value, str):
        return False

    return bool(
        re.fullmatch(
            r"[0-9+\-*/().\s^,]+",
            value.strip()
        )
    )


def answer_score(domain, expected, predicted):

    if not isinstance(expected, str):
        return 0.0

    if not isinstance(predicted, str):
        return 0.0

    if not expected.strip() or not predicted.strip():
        return 0.0

    if len(predicted) > 500:
        return 0.0

    if domain == "mathematiques":

        return float(
            math_equivalent(expected, predicted)
        )

    if is_numeric_answer(expected):

        if not is_numeric_answer(predicted):
            return 0.0

        return float(
            math_equivalent(expected, predicted)
        )

    return float(
        normalize_text(expected)
        == normalize_text(predicted)
    )


def pedagogical_metric(example, prediction, trace=None):

    return answer_score(
        domain=getattr(example, "domain", ""),
        expected=getattr(example, "answer", ""),
        predicted=getattr(prediction, "answer", "")
    )

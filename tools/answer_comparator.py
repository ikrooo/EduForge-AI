import re
import unicodedata

from decimal import Decimal, InvalidOperation


NUMERIC_PATTERN = re.compile(
    r"^[+-]?(?:\d+(?:[.,]\d*)?|[.,]\d+)"
    r"(?:[eE][+-]?\d+)?$"
)


def normalize_answer(value: str) -> str:

    return unicodedata.normalize(
        "NFC", value
    ).strip()


def parse_number(value: str):

    value = normalize_answer(value)

    if not NUMERIC_PATTERN.fullmatch(value):
        return None

    try:

        number = Decimal(
            value.replace(",", ".")
        )

        if not number.is_finite():
            return None

        return number

    except InvalidOperation:
        return None


def answers_match(
    expected: str,
    computed: str
) -> bool:

    expected = normalize_answer(expected)
    computed = normalize_answer(computed)

    if not expected or not computed:
        return False

    expected_number = parse_number(expected)
    computed_number = parse_number(computed)

    if (
        expected_number is not None
        and computed_number is not None
    ):

        return expected_number == computed_number

    return expected == computed

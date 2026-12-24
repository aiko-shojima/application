import csv
from decimal import Decimal, InvalidOperation

COLUMNS = ["request_number", "category", "amount"]


def load_requests(path) -> dict[str, dict[str, Decimal]]:
    result: dict[str, dict[str, Decimal]] = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != COLUMNS:
            raise ValueError(f"列は {COLUMNS} にしてください")
        for line, row in enumerate(reader, start=2):
            number, category, amount = ((row[c] or "").strip() for c in COLUMNS)
            if not (number and category and amount) or None in row:
                raise ValueError(f"{line}行目: 欠損または余分な列があります")
            try:
                value = Decimal(amount)
            except InvalidOperation:
                raise ValueError(f"{line}行目: 金額が不正です") from None
            if not value.is_finite() or value < 0:
                raise ValueError(f"{line}行目: 金額が不正です")
            amounts = result.setdefault(number, {})
            if category in amounts:
                raise ValueError(f"{line}行目: 申請番号と区分が重複しています")
            amounts[category] = value
    return result

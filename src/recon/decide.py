from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP
from .extraction import Extraction
from .models import Judgment, Outcome, Reason

TAXABLE = ("新幹線料金", "電車料金", "宿泊費")
NON_TAXABLE = ("宿泊税",)


def expected_rate(name: str) -> int | None:
    """対象区分なら税率(対象外は None)。対象でない品目は KeyError。"""
    if name in TAXABLE or name.endswith("受講料"):
        return 10
    if name in NON_TAXABLE:
        return None
    raise KeyError(name)


def _hold(reason, number):
    return Outcome(judgment=Judgment.HOLD, reason=reason, request_number=number)


def _mismatch(reason, number, diff=None):
    return Outcome(judgment=Judgment.MISMATCH, reason=reason, request_number=number, diff=diff)


def _tax_ok(e: Extraction) -> bool:
    bases: dict[int, Decimal] = {}
    for line in e.lines:
        if line.rate != expected_rate(line.name):
            return False
        if line.rate is not None:
            bases[line.rate] = bases.get(line.rate, Decimal(0)) + line.amount
    if set(bases) != set(e.taxes):
        return False
    for rate, base in bases.items():
        raw = base * rate / (100 + rate)
        allowed = {raw.quantize(Decimal(1), rounding=r) for r in (ROUND_FLOOR, ROUND_HALF_UP, ROUND_CEILING)}
        if e.taxes[rate] not in allowed:
            return False
    return True


def decide(first: Extraction, second: Extraction, requests: dict, is_duplicate: bool) -> Outcome:
    agreed = first.request_number == second.request_number
    number = first.request_number if agreed and first.request_number in requests else None
    e = first
    if first != second or not (e.issuer and e.invoice_number and e.request_number and e.lines) or e.total is None:
        return _hold(Reason.UNREADABLE, number)
    try:
        for line in e.lines:
            expected_rate(line.name)
    except KeyError:
        return _hold(Reason.UNSUPPORTED, number)
    if sum(line.amount for line in e.lines) != e.total:
        return _hold(Reason.TOTAL_ERROR, number)
    if number is None:
        return _hold(Reason.REQUEST_NOT_FOUND, None)
    if is_duplicate:
        return _mismatch(Reason.DUPLICATE, number)
    if not _tax_ok(e):
        return _mismatch(Reason.TAX_ERROR, number)
    claimed: dict[str, Decimal] = {}
    for line in e.lines:
        claimed[line.name] = claimed.get(line.name, Decimal(0)) + line.amount
    approved = requests[number]
    if claimed != approved:
        # 合計が同じで区分の内訳だけ違う場合も不一致
        return _mismatch(Reason.AMOUNT_DIFF, number, e.total - sum(approved.values()))
    return Outcome(judgment=Judgment.MATCH, reason=Reason.OK, request_number=number, diff=0)

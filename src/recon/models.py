from decimal import Decimal
from enum import Enum
from pydantic import BaseModel, ConfigDict, model_validator


class Judgment(str, Enum):
    MATCH = "一致"
    MISMATCH = "不一致"
    HOLD = "保留"


class Reason(str, Enum):
    OK = "OK"
    AMOUNT_DIFF = "AMOUNT_DIFF"
    TAX_ERROR = "TAX_ERROR"
    DUPLICATE = "DUPLICATE"
    UNREADABLE = "UNREADABLE"
    REQUEST_NOT_FOUND = "REQUEST_NOT_FOUND"
    TOTAL_ERROR = "TOTAL_ERROR"
    UNSUPPORTED = "UNSUPPORTED"


ALLOWED = {
    Judgment.MATCH: {Reason.OK},
    Judgment.MISMATCH: {Reason.AMOUNT_DIFF, Reason.TAX_ERROR, Reason.DUPLICATE},
    Judgment.HOLD: {Reason.UNREADABLE, Reason.REQUEST_NOT_FOUND, Reason.TOTAL_ERROR, Reason.UNSUPPORTED},
}


class Outcome(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    judgment: Judgment
    reason: Reason
    request_number: str | None = None
    diff: Decimal | None = None

    @model_validator(mode="after")
    def consistent(self):
        if self.reason not in ALLOWED[self.judgment]:
            raise ValueError("判定と理由区分が矛盾しています")
        return self

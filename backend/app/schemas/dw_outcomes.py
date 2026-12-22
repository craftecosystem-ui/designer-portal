from datetime import date
from decimal import Decimal
from typing import Literal, Self

from pydantic import Field, model_validator

from app.schemas.common import APIModel

MAX_OUTCOME_ROWS = 60
MAX_OUTCOME_PHOTOS = 40
MAX_OUTCOME_NAME = 160
MAX_OUTCOME_NOTE = 4000
MAX_COUNT = 10_000_000


class OutcomePrototypeIn(APIModel):
    stageEntryId: str | None = Field(default=None, min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=MAX_OUTCOME_NAME)
    adopted: bool
    unitsMade: int | None = Field(default=None, ge=0, le=MAX_COUNT)


class OutcomeEventIn(APIModel):
    kind: Literal["EXHIBITION", "FAIR"]
    name: str = Field(min_length=1, max_length=MAX_OUTCOME_NAME)
    place: str | None = Field(default=None, max_length=MAX_OUTCOME_NAME)
    startsOn: date | None = None
    endsOn: date | None = None
    ordersCount: int | None = Field(default=None, ge=0, le=MAX_COUNT)
    salesValue: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2)

    @model_validator(mode="after")
    def _ends_on_or_after_it_starts(self) -> Self:
        if self.startsOn and self.endsOn and self.endsOn < self.startsOn:
            raise ValueError("An event cannot end before it starts.")
        return self


class OutcomeIncomeIn(APIModel):
    artisanId: str | None = Field(default=None, min_length=1, max_length=64)
    artisanName: str = Field(min_length=1, max_length=MAX_OUTCOME_NAME)
    monthlyIncomeBefore: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    monthlyIncomeNow: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    note: str | None = Field(default=None, max_length=1000)


class OutcomeFollowUpSave(APIModel):
    version: int = Field(ge=0)
    status: Literal["RECORDED", "UNREACHABLE"]
    prototypeAdopted: bool | None = None
    prototypes: list[OutcomePrototypeIn] = Field(default_factory=list, max_length=MAX_OUTCOME_ROWS)
    unitsMade: int | None = Field(default=None, ge=0, le=MAX_COUNT)
    ordersCount: int | None = Field(default=None, ge=0, le=MAX_COUNT)
    ordersValue: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2)
    events: list[OutcomeEventIn] = Field(default_factory=list, max_length=MAX_OUTCOME_ROWS)
    incomes: list[OutcomeIncomeIn] = Field(default_factory=list, max_length=MAX_OUTCOME_ROWS)
    notes: str | None = Field(default=None, max_length=MAX_OUTCOME_NOTE)

    @model_validator(mode="after")
    def _each_prototype_and_artisan_once(self) -> Self:
        entries = [p.stageEntryId.strip() for p in self.prototypes if p.stageEntryId and p.stageEntryId.strip()]
        if len(entries) != len(set(entries)):
            raise ValueError("Each prototype can be listed once.")
        artisans = [i.artisanId.strip() for i in self.incomes if i.artisanId and i.artisanId.strip()]
        if len(artisans) != len(set(artisans)):
            raise ValueError("Each artisan can be listed once.")
        return self


class OutcomePhotosFile(APIModel):
    mediaIds: list[str] = Field(min_length=1, max_length=MAX_OUTCOME_PHOTOS)

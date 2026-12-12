import pytest
from pydantic import ValidationError

from app.schemas.records import (
    ProductCreate,
    ProductUpdate,
)

PRODUCT_MEASURES = ("lengthInches", "breadthInches", "heightInches", "costOfMaking", "sellingPrice")
PRODUCT_IDENTITY = {
    "craftName": "Ajrakh",
    "place": "Ajrakhpur",
    "artisanName": "R. Khatri",
    "productName": "Stole",
}
LOCATION = {"latitude": 23.24, "longitude": 69.67}


def _errors_for(exc: ValidationError, field: str) -> list[dict]:
    return [error for error in exc.errors() if error["loc"] == (field,)]


@pytest.mark.parametrize("field", PRODUCT_MEASURES)
def test_product_refuses_a_negative_on_create_and_names_the_column(field: str) -> None:
    with pytest.raises(ValidationError) as caught:
        ProductCreate.model_validate({**PRODUCT_IDENTITY, "location": LOCATION, field: "-40"})
    assert _errors_for(caught.value, field), caught.value.errors()


@pytest.mark.parametrize("field", PRODUCT_MEASURES)
def test_product_refuses_a_negative_on_update_too(field: str) -> None:
    with pytest.raises(ValidationError) as caught:
        ProductUpdate.model_validate({field: "-0.01"})
    assert _errors_for(caught.value, field), caught.value.errors()

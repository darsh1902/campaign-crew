import pytest
from pydantic import ValidationError

from schemas.campaign import CampaignBrief

# The same field names that the React form uses.
FORM_DATA = {
    "productName": "Test Mug",
    "productDescription": "A ceramic mug that keeps coffee warm.",
    "targetAudience": "Office workers",
    "objective": "Launch awareness",
}


def test_accepts_react_field_names_and_optional_fields_can_be_missing():
    brief = CampaignBrief.model_validate(FORM_DATA)

    assert brief.product_name == "Test Mug"
    assert brief.competitors == ""
    assert brief.platforms == []


@pytest.mark.parametrize(
    ("field", "bad_value"),
    [
        ("productName", ""),
        ("productName", "   "),
        ("productName", "x" * 101),
        ("productDescription", "Too short"),
        ("targetAudience", "Me"),
        ("objective", "Go"),
        ("competitors", "x" * 3001),
        ("budget", "x" * 101),
        ("platforms", ["MySpace"]),
    ],
)
def test_rejects_bad_values(field, bad_value):
    with pytest.raises(ValidationError):
        CampaignBrief.model_validate({**FORM_DATA, field: bad_value})

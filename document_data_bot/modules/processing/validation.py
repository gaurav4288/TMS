"""
Pydantic validators for LLM output validation
Ensures extracted tender fields meet domain constraints before saving to DB
"""

import re
from typing import Optional, List, Any
from pydantic import BaseModel, validator, ValidationError
import logging

logger = logging.getLogger(__name__)

# Check if Pydantic is available
try:
    from pydantic import BaseModel, validator

    PYDANTIC_AVAILABLE = True
except ImportError:
    PYDANTIC_AVAILABLE = False
    logger.warning("Pydantic not available - validation disabled")


class TenderSchemaValidator(BaseModel):
    """Pydantic model for validating tender extraction output before DB persistence"""

    tender_number: Optional[str] = None
    title: Optional[str] = None
    source_portal: Optional[str] = None
    opening_date: Optional[str] = None
    closing_date: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    address: Optional[str] = None
    emd_value: Optional[str] = None
    tender_value: Optional[str] = None
    eligibility: Optional[str] = None
    year_of_experience: Optional[str] = None
    issuing_body: Optional[str] = None

    @validator("pincode")
    def pincode_must_be_six_digits(cls, v):
        """Pincode must be exactly 6 digits"""
        if v is not None and not re.match(r"^\d{6}$", str(v).strip()):
            logger.warning(f"Invalid pincode format: {v}. Expected 6 digits.")
            return None
        return v

    @validator("opening_date", "closing_date", pre=True)
    def normalize_date(cls, v):
        """Normalize date fields to ISO format YYYY-MM-DD"""
        if not v:
            return None
        v_str = str(v).strip()
        # Try common formats
        date_patterns = [
            (
                r"(\d{4})-(\d{1,2})-(\d{1,2})",
                lambda m: f"{m.group(1)}-{m.group(2).zfill(2)}-{m.group(3).zfill(2)}",
            ),
            (
                r"(\d{1,2})/(\d{1,2})/(\d{4})",
                lambda m: f"{m.group(3)}-{m.group(2).zfill(2)}-{m.group(1).zfill(2)}",
            ),
            (
                r"(\d{1,2})-(\d{1,2})-(\d{4})",
                lambda m: f"{m.group(3)}-{m.group(2).zfill(2)}-{m.group(1).zfill(2)}",
            ),
        ]
        for pattern, formatter in date_patterns:
            match = re.search(pattern, v_str)
            if match:
                return formatter(match)
        logger.warning(f"Could not normalize date: {v}")
        return v

    @validator("emd_value", "tender_value", pre=True)
    def clean_numeric_fields(cls, v):
        """Remove currency symbols and non-numeric characters"""
        if not v:
            return None
        v_str = str(v).strip()
        # Remove common currency symbols and keep only digits and decimal point
        cleaned = re.sub(r"[^\d.]", "", v_str)
        if not cleaned:
            logger.warning(f"Could not extract numeric value from: {v}")
            return None
        return cleaned

    @validator("eligibility", pre=True)
    def convert_list_fields(cls, v):
        """Convert newline-separated strings to lists where appropriate"""
        if isinstance(v, list):
            return v
        if not v:
            return None
        v_str = str(v).strip()
        # If contains newlines, split into list
        if "\n" in v_str or "," in v_str:
            items = re.split(r"\n|,", v_str)
            return [item.strip() for item in items if item.strip()]
        return v

    class Config:
        # Allow extra fields without raising errors
        extra = "allow"
        # Allow arbitrary types
        arbitrary_types_allowed = True


def validate_and_clean_data(extraction_result: dict) -> tuple[dict, List[str]]:
    """
    Validate LLM output using Pydantic model and return cleaned data + validation errors

    Args:
        extraction_result: Raw LLM extraction dictionary

    Returns:
        Tuple of (cleaned_data_dict, list_of_validation_errors)
    """
    if not PYDANTIC_AVAILABLE:
        logger.warning("Pydantic validation skipped (not available)")
        return extraction_result, []

    errors = []

    try:
        # Validate using Pydantic
        validated = TenderSchemaValidator(**extraction_result)
        cleaned = validated.dict(exclude_none=True)
        logger.info(f"✓ Validation passed for {len(cleaned)} fields")
        return cleaned, []

    except ValidationError as e:
        logger.warning(f"⚠ Validation errors detected: {e.error_count()} issue(s)")
        # Extract and log validation errors
        for err in e.errors():
            field = ".".join(str(x) for x in err["loc"])
            msg = f"  {field}: {err['msg']}"
            errors.append(msg)
            logger.warning(msg)

        # Return partial data (validated fields only)
        cleaned = {}
        for field_name in extraction_result:
            try:
                # Try to validate individual field
                test_dict = {field_name: extraction_result[field_name]}
                validated = TenderSchemaValidator(**test_dict)
                cleaned[field_name] = validated.dict()[field_name]
            except ValidationError:
                # Skip field if invalid
                pass

        return cleaned, errors


# Backward compatibility: log validation without raising
def safe_validate(data: dict) -> dict:
    """Non-blocking validation that logs issues but doesn't fail"""
    cleaned, errors = validate_and_clean_data(data)
    if errors:
        logger.warning(
            f"Data validation had {len(errors)} issue(s) - some fields may be excluded"
        )
    return cleaned

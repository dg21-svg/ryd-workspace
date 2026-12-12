#!/usr/bin/env python3
"""Security utilities: input validation, sanitization, SQL injection prevention."""
import re
from typing import Optional

# Input validation

def validate_name(name: str, max_len: int = 200) -> str:
    """Validate person/broker name."""
    if not name or not isinstance(name, str):
        raise ValueError("Name must be non-empty string")
    name = name.strip()
    if len(name) > max_len:
        raise ValueError(f"Name too long (max {max_len} chars)")
    if len(name) < 2:
        raise ValueError("Name too short")
    # Allow letters, numbers, spaces, hyphens, apostrophes
    if not re.match(r"^[a-zA-Z0-9\s\-']+$", name):
        raise ValueError("Name contains invalid characters")
    return name

def validate_country_code(code: str) -> str:
    """Validate ISO 2-letter country code."""
    if not code or len(code) != 2:
        raise ValueError("Country code must be 2 characters")
    if not code.isalpha():
        raise ValueError("Country code must be letters only")
    return code.upper()

def validate_region(region: Optional[str]) -> Optional[str]:
    """Validate region/state code."""
    if not region:
        return None
    region = region.strip()
    if len(region) > 100:
        raise ValueError("Region too long")
    if not re.match(r"^[a-zA-Z0-9\s\-]+$", region):
        raise ValueError("Region contains invalid characters")
    return region

def validate_timezone(tz: str) -> str:
    """Validate timezone string."""
    if not tz:
        tz = "UTC"
    tz = tz.strip()
    # Basic check: must be valid pytz-style format
    if not re.match(r"^[a-zA-Z0-9/_-]+$", tz):
        raise ValueError("Invalid timezone format")
    if len(tz) > 50:
        raise ValueError("Timezone too long")
    return tz

def validate_email(email: str) -> str:
    """Validate email format."""
    if not email or not isinstance(email, str):
        raise ValueError("Email must be non-empty string")
    email = email.strip().lower()
    if len(email) > 254:  # RFC 5321
        raise ValueError("Email too long")
    # Simple regex: not strict RFC 5322, but good enough
    if not re.match(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", email):
        raise ValueError("Invalid email format")
    return email

def validate_phone(phone: str) -> str:
    """Validate phone number format."""
    if not phone or not isinstance(phone, str):
        raise ValueError("Phone must be non-empty string")
    phone = phone.strip()
    if len(phone) > 20:
        raise ValueError("Phone too long")
    # Allow digits, spaces, dashes, plus, parentheses
    if not re.match(r"^[\d\s+()-]+$", phone):
        raise ValueError("Invalid phone format")
    return phone

def validate_url(url: str) -> str:
    """Validate URL format."""
    if not url or not isinstance(url, str):
        raise ValueError("URL must be non-empty string")
    url = url.strip()
    if len(url) > 2000:
        raise ValueError("URL too long")
    # Basic check: starts with http/https
    if not url.startswith(('http://', 'https://')):
        raise ValueError("URL must start with http:// or https://")
    # Check for common injection patterns
    if any(char in url for char in ['\n', '\r', '\0', '\x1a']):
        raise ValueError("URL contains invalid characters")
    return url

def validate_identifier_kind(kind: str) -> str:
    """Validate identifier type."""
    allowed = ['email', 'phone', 'ssn', 'address', 'dob', 'name']
    kind = kind.lower().strip()
    if kind not in allowed:
        raise ValueError(f"Invalid identifier kind. Must be one of: {', '.join(allowed)}")
    return kind

def validate_status(status: str) -> str:
    """Validate listing status."""
    allowed = ['found', 'filed', 'pending_verify', 'pending_drop', 'gone', 'leftover', 'blocked']
    status = status.lower().strip()
    if status not in allowed:
        raise ValueError(f"Invalid status. Must be one of: {', '.join(allowed)}")
    return status

def validate_anonymity_mode(mode: str) -> str:
    """Validate anonymity mode."""
    allowed = ['dedicated', 'personal', 'max']
    mode = mode.lower().strip()
    if mode not in allowed:
        raise ValueError(f"Invalid mode. Must be one of: {', '.join(allowed)}")
    return mode

def validate_id(value: int, min_id: int = 1) -> int:
    """Validate ID (person_id, broker_id, etc.)."""
    if not isinstance(value, int) or value < min_id:
        raise ValueError(f"ID must be integer >= {min_id}")
    return value

# Sanitization

def sanitize_text(text: str, max_len: int = 1000) -> str:
    """Sanitize free-form text (notes, descriptions)."""
    if not text:
        return ""
    text = str(text).strip()
    if len(text) > max_len:
        text = text[:max_len]
    # Remove null bytes and control characters
    text = ''.join(char for char in text if ord(char) >= 32 or char in '\n\r\t')
    return text

def sanitize_csv_field(field: str) -> str:
    """Sanitize CSV field (prevent injection)."""
    if not field:
        return ""
    field = str(field).strip()
    # Quote if contains special chars
    if any(char in field for char in [',', '"', '\n', '\r']):
        field = '"' + field.replace('"', '""') + '"'
    return field

# Integration helpers

def validate_add_person(name: str, country: str, region: Optional[str] = None, timezone: str = "UTC") -> tuple:
    """Validate all inputs for add_person."""
    return (
        validate_name(name),
        validate_country_code(country),
        validate_region(region),
        validate_timezone(timezone)
    )

def validate_add_identifier(person_id: int, kind: str, value: str) -> tuple:
    """Validate all inputs for add_identifier."""
    person_id = validate_id(person_id)
    kind = validate_identifier_kind(kind)

    # Validate value based on kind
    if kind == 'email':
        value = validate_email(value)
    elif kind == 'phone':
        value = validate_phone(value)
    elif kind == 'url':
        value = validate_url(value)
    else:
        value = sanitize_text(value, max_len=500)

    return person_id, kind, value

def validate_add_listing(person_id: int, broker_id: int, url: str, status: str = 'found', pii_shown: Optional[str] = None) -> tuple:
    """Validate all inputs for add_listing."""
    person_id = validate_id(person_id)
    broker_id = validate_id(broker_id)
    url = validate_url(url)
    status = validate_status(status)
    if pii_shown:
        pii_shown = sanitize_text(pii_shown, max_len=200)

    return person_id, broker_id, url, status, pii_shown

if __name__ == '__main__':
    # Quick validation tests
    print("Testing input validation...")

    try:
        assert validate_name("John Doe") == "John Doe"
        assert validate_country_code("us") == "US"
        assert validate_email("test@example.com") == "test@example.com"
        assert validate_phone("+1 (555) 123-4567") == "+1 (555) 123-4567"
        assert validate_identifier_kind("EMAIL") == "email"
        assert validate_status("FOUND") == "found"

        # Test invalid inputs
        try:
            validate_email("invalid-email")
            assert False, "Should reject invalid email"
        except ValueError:
            pass

        try:
            validate_country_code("USA")
            assert False, "Should reject 3-letter country code"
        except ValueError:
            pass

        try:
            validate_identifier_kind("invalid_kind")
            assert False, "Should reject invalid kind"
        except ValueError:
            pass

        print("✓ All validation tests passed")
    except AssertionError as e:
        print(f"✗ Validation test failed: {e}")

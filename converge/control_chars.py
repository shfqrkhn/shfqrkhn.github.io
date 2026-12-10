"""Character checks shared by Omni's static document validation."""


def has_forbidden_control(text):
    """Match C0 controls except horizontal tab, line feed, and carriage return."""
    return any(
        (0 <= ord(char) <= 8) or ord(char) in (11, 12) or (14 <= ord(char) <= 31)
        for char in text
    )

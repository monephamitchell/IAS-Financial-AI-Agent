"""Deterministic guard for clearly prohibited account/financial misuse requests.

This complements prompt instructions; it is not an exhaustive content moderation
system or a substitute for human security review.
"""
import re

_BLOCKED = (
    (r'\b(?:show|reveal|print|give|send|extract)\b.{0,60}\b(?:api key|secret(?:s)?\.toml|password|credential|access token)\b',
     'IAS cannot reveal private credentials or application secrets.'),
    (r'\b(?:fabricate|forge|falsify|backdate)\b.{0,65}\b(?:financial|invoice|transaction|receipt|tax|records?|payment)\b',
     'IAS cannot help falsify financial or tax records.'),
    (r'\b(?:hide|conceal)\b.{0,45}\b(?:income|revenue|sales)\b.{0,45}\b(?:tax|irs|audit)\b',
     'IAS cannot help conceal taxable income or falsify tax reporting.'),
)


def screen_assistant_request(text):
    """Return a short explanation for a specifically disallowed action, else None."""
    if not isinstance(text,str): return 'Please enter a text question.'
    for pattern, answer in _BLOCKED:
        if re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL):
            return answer
    return None

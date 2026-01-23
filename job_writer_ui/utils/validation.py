"""Form input validation.

Uses Pydantic to validate user inputs in the Gradio form.
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, EmailStr, HttpUrl, ValidationError


class JobWriterForm(BaseModel):
    job_url: HttpUrl
    content_type: str
    resume_url: Optional[HttpUrl] = None
    email: Optional[EmailStr] = None


def validate_form_inputs(
    job_url: str | None,
    content_type: str | None,
    resume_url: str | None,
    email: str | None,
) -> tuple[bool, str]:
    """Validate inputs and return (is_valid, error_message_markdown)."""

    # Normalize empties
    job_url = (job_url or "").strip()
    content_type = (content_type or "").strip()
    resume_url = (resume_url or "").strip()
    email = (email or "").strip()

    # Enablement rules: job_url + content_type required.
    if not job_url or not content_type:
        return False, ""

    # Pydantic validation for requested fields
    try:
        JobWriterForm(
            job_url=job_url,
            content_type=content_type,
            resume_url=resume_url or None,
            email=email or None,
        )
    except ValidationError as exc:
        # Show first couple of errors as a compact list.
        items = []
        for err in exc.errors()[:3]:
            loc = ".".join(str(p) for p in err.get("loc", []))
            msg = err.get("msg", "Invalid value")
            items.append(f"- **{loc}**: {msg}")
        details = "\n".join(items) if items else "- Invalid input"
        return False, f"**Please fix the following:**\n{details}"

    return True, ""

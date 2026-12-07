"""Tenant identity primitives shared by local and server-backed workflows."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID


class TenantContextError(ValueError):
    """Raised when a tenant identity is missing or malformed."""


@dataclass(frozen=True)
class TenantContext:
    """A normalized school identity used to scope staging and synchronization."""

    school_id: UUID
    school_slug: str

    def __post_init__(self) -> None:
        slug = self.school_slug.strip().casefold()
        if not slug or any(
            character not in "abcdefghijklmnopqrstuvwxyz0123456789-" for character in slug
        ):
            raise TenantContextError(
                "school_slug must contain only lowercase letters, numbers, and hyphens."
            )
        object.__setattr__(self, "school_slug", slug)

    @classmethod
    def create(cls, school_id: UUID | str, school_slug: str) -> "TenantContext":
        try:
            normalized_id = UUID(str(school_id))
        except (ValueError, TypeError, AttributeError) as error:
            raise TenantContextError("school_id must be a valid UUID.") from error
        return cls(normalized_id, school_slug)

    def as_dict(self) -> dict[str, str]:
        return {"school_id": str(self.school_id), "school_slug": self.school_slug}

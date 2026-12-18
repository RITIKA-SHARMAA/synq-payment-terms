"""Strict request/response schemas will be implemented here."""
from typing import Literal
from pydantic import (
    BaseModel, ConfigDict, StrictInt,
    model_validator, field_validator
)


class EventIn(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    event_id: str
    document_id: str
    revision: StrictInt
    operation: Literal["upsert", "withdraw"]

    supplier: str | None = None
    visibility: Literal["operations", "finance"] | None = None
    excerpt: str | None = None

    @field_validator("event_id", "document_id")
    @classmethod
    def check_identifiers(cls, value):
        if not value.strip():
            raise ValueError("Must not be empty")
        return value

    @model_validator(mode="after")
    def check_event(self):
        if self.revision <= 0:
            raise ValueError("Revision must be positive")

        fields = {"supplier", "visibility", "excerpt"}

        if self.operation == "upsert":
            for field in fields:
                if field not in self.model_fields_set:
                    raise ValueError(f"{field} is required for upsert")
                if getattr(self, field) is None:
                    raise ValueError(f"{field} cannot be null")

        if self.operation == "withdraw":
            for field in fields:
                if field in self.model_fields_set:
                    raise ValueError(f"{field} must be absent for withdraw")

        return self
    
    
    

class AnswerIn(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    supplier: str
    question: str

    @field_validator("supplier")
    @classmethod
    def check_supplier(cls, value):
        if not value.strip():
            raise ValueError("Supplier must not be empty")
        return value

    @field_validator("question")
    @classmethod
    def check_question(cls, value):
        if value.strip().lower() != "what are the payment terms?":
            raise ValueError("unsupported_question")
        return value

"""The six actions an agent can take, each with a typed schema."""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError


class ActionError(Exception):
    """The action was not possible. The message is shown to the model."""


class _Action(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ListFiles(_Action):
    name: Literal["list_files"]


class ReadFile(_Action):
    name: Literal["read_file"]
    path: str
    start: int = Field(default=1, ge=1)
    end: int | None = Field(default=None, ge=1)


class Search(_Action):
    name: Literal["search"]
    text: str = Field(min_length=1)


class EditFile(_Action):
    name: Literal["edit_file"]
    path: str
    old: str = Field(min_length=1)
    new: str


class RunTests(_Action):
    name: Literal["run_tests"]


class Submit(_Action):
    name: Literal["submit"]


Action = Annotated[
    ListFiles | ReadFile | Search | EditFile | RunTests | Submit,
    Field(discriminator="name"),
]

ALL_ACTIONS = ("list_files", "read_file", "search", "edit_file", "run_tests", "submit")

_adapter: TypeAdapter[Action] = TypeAdapter(Action)


def describe_errors(error: ValidationError) -> str:
    """Turn a Pydantic error into one short line a model can act on."""
    parts = []
    for item in error.errors():
        where = ".".join(str(part) for part in item["loc"])
        parts.append(f"{where}: {item['msg']}" if where else item["msg"])
    return "; ".join(parts)


def parse_action(raw: Any, allowed: tuple[str, ...] = ALL_ACTIONS) -> Action:
    """Validate a raw dict (or an action object) and check it is allowed in this episode."""
    try:
        action = _adapter.validate_python(raw)
    except ValidationError as error:
        raise ActionError(f"Invalid action: {describe_errors(error)}") from error
    if action.name not in allowed:
        raise ActionError(f"Action {action.name!r} is not available. Use: {', '.join(allowed)}")
    return action

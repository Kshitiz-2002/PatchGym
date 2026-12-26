"""One model call: the issue and all code go in, a list of edits comes out."""

from pydantic import BaseModel, ConfigDict, Field

from patchgym import prompts
from patchgym.actions import EditFile, Submit
from patchgym.env import StepResult
from patchgym.providers.base import Message
from patchgym.systems.session import Session


class Edit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str
    old: str = Field(min_length=1)
    new: str


class OneShotReply(BaseModel):
    thought: str = ""
    edits: list[Edit]


def run_one_shot(session: Session, task_id: str) -> StepResult:
    observation = session.start(task_id)
    request = prompts.one_shot_request(observation.text, session.env.workspace.files)
    messages = [
        Message(role="system", text=prompts.ONE_SHOT),
        Message(role="user", text=request),
    ]
    session.log({"kind": "prompt", "messages": [message.model_dump() for message in messages]})

    reply = session.ask(messages, OneShotReply)
    if reply is None:
        return session.give_up()
    for edit in reply.edits:
        # An edit that cannot be applied is skipped: there is no second look in this system.
        action = EditFile(name="edit_file", path=edit.path, old=edit.old, new=edit.new)
        result = session.act(action)
        if result[2]:
            return result
    return session.act(Submit(name="submit"))

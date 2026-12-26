"""The agent loop: ask for one action, do it, show the result, repeat."""

from pydantic import BaseModel

from patchgym import prompts
from patchgym.actions import Action
from patchgym.env import StepResult
from patchgym.providers.base import Message
from patchgym.systems.session import Session


class AgentReply(BaseModel):
    thought: str = ""
    action: Action


def run_agent(session: Session, task_id: str) -> StepResult:
    """Used with and without run_tests. Only the environment's allowed actions differ."""
    env = session.env
    observation = session.start(task_id)
    system = prompts.agent_prompt(env.allowed_actions, env.limits.max_steps)
    messages = [
        Message(role="system", text=system),
        Message(role="user", text=observation.text),
    ]
    session.log({"kind": "prompt", "messages": [message.model_dump() for message in messages]})

    while True:
        reply = session.ask(messages, AgentReply)
        if reply is None:
            return session.give_up()
        result = session.act(reply.action)
        observation, _, done, _ = result
        if done:
            return result
        text = prompts.step_result(observation.text, observation.steps_left)
        messages.append(Message(role="user", text=text))

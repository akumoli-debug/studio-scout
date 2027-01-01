"""A bounded, synchronous conversation. One instance per case, no shared memory."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Reply:
    text: str
    value: object
    sources: tuple[str, ...] = ()
    kind: str = "reply"


@dataclass(frozen=True)
class Request:
    sender: str
    topic: str
    value: object
    turn: int


class Room:
    """Dispatch to the owner of a fact, including follow-up questions from handlers."""

    LIMIT = 24

    def __init__(self, agents):
        self.agents = dict(agents)
        self.handlers = {}
        self.messages = []
        self.history = {role: [] for role in agents}
        self._answers = {}
        self._stack = []

    def register(self, role, topic, handle):
        if role not in self.agents or (role, topic) in self.handlers:
            raise ValueError("Each topic needs one handler per recipient.")
        self.handlers[role, topic] = handle

    def _send(self, sender, recipient, topic, kind, text, parent, sources):
        if sender not in self.agents or recipient not in self.agents or sender == recipient:
            raise ValueError("Choose two distinct agents.")
        if len(self.messages) >= self.LIMIT:
            raise ValueError("Conversation limit reached. Escalate for human review.")
        turn = len(self.messages) + 1
        if parent is not None and not 1 <= parent < turn:
            raise ValueError("Reply must refer to a previous turn.")
        self.messages.append(dict(id=turn, sender=sender, recipient=recipient, topic=topic,
                                  kind=kind, text=text, reply_to=parent, sources=list(sources)))
        for role in (sender, recipient):
            self.history[role].append(turn)
        return turn

    def recall(self, role, peer, topic):
        """Only a direct answer received by this role in this room can be reused."""
        return self._answers[role, peer, topic]

    def ask(self, sender, recipient, topic, text, *, proposal=None, sources=()):
        """Pause the caller until a peer answers. Only the structured answer drives logic."""
        key = recipient, topic
        if key not in self.handlers or key in self._stack:
            raise ValueError("Unowned or circular question. Escalate for human review.")
        if self._stack and sender != self._stack[-1][0]:
            raise ValueError("Only the responding agent can request clarification.")
        turn = self._send(sender, recipient, topic, "ask" if proposal is None else "share",
                          text, None, sources)
        self._stack.append(key)
        try:
            answer = self.handlers[key](Request(sender, topic, proposal, turn))
            if answer.kind not in {"reply", "challenge", "revise", "hold"}:
                raise ValueError("Unexpected response.")
            # Attribute a recommendation to the direct answers this agent used.
            refs = tuple(f"Turn {i}" for i in self.history[recipient] if i > turn
                         and self.messages[i-1]["recipient"] == recipient)
            response = self._send(recipient, sender, topic, answer.kind, answer.text, turn,
                                  answer.sources + refs)
            self._answers[sender, recipient, topic] = (answer.value, response)
            return answer.value
        finally:
            self._stack.pop()

    def finish(self, namespace, status, owner, action, *, question=None, blockers=()):
        if self._stack:
            raise ValueError("Resolve outstanding requests before review.")
        refs = [f"Turn {i}" for i in self.history["review"]
                if self.messages[i-1]["recipient"] == "review"]
        self._send("review", owner, "next step", "hold" if status == "hold" else "decision",
                   action, None, refs)
        return dict(namespace=namespace, agents=self.agents, messages=self.messages,
                    context=self.history,
                    summary=dict(status=status, owner=owner, next_action=action,
                                 question=question, blockers=list(dict.fromkeys(blockers))),
                    human_review_only=True, approved_for_contact=False, clearance_granted=False,
                    sending_enabled=False, purchase_enabled=False, automatic_activation=False)

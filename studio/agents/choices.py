"""The same bounded actions are available in the simulator and in local operator proposals."""
from . import approach, signals
from ..battlecards import CARDS

LEVELS = dict(zip(("base", "light", "medium", "strong"), signals.WEIGHTS))
ACTIONS = {"targeting": tuple(LEVELS), "evidence": tuple(LEVELS),
           "approach": ("base", "specific", "inventory"), "coach": ("ask", "show")}
VERSION = "expanded-1"


def validate(actions):
    if not isinstance(actions, dict) or set(actions) != set(ACTIONS):
        raise ValueError("Supply one choice per decision.")
    for agent, choice in actions.items():
        if choice not in ACTIONS[agent]:
            raise ValueError("Unknown action for " + agent)
    return actions


def baseline():
    return {name: choices[0] for name, choices in ACTIONS.items()}


def choose_question(topic, choice):
    if choice == "base":
        return None
    if choice == "specific":
        return approach.ASK[topic]
    if choice == "inventory":
        return approach.LIMITED.get(topic, "Could we review a short inventory without receiving any files?")
    raise ValueError("Unknown question.")


def rehearsal(topic, choice):
    if choice not in ACTIONS["coach"]:
        raise ValueError("Unknown coaching action.")
    return getattr(CARDS[topic], choice)


def select(options, action):
    """A tuple is (original normalized score, bounded support). Ties keep the source order."""
    return max(range(len(options)), key=lambda i: signals.mix(*options[i], LEVELS[action]))

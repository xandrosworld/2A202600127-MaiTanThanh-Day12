"""Offline mock LLM for local development and grading."""
import random
import time


MOCK_RESPONSES = {
    "default": [
        "This is a mock AI response used for deployment practice.",
        "The production agent is responding correctly with the offline mock LLM.",
        "Your request was processed successfully by the Day 12 production agent.",
    ],
    "docker": [
        "Docker packages your app and dependencies so it runs the same everywhere.",
    ],
    "deploy": [
        "Deployment moves your application from local development to a public runtime.",
    ],
    "redis": [
        "Redis is used here to store shared state so multiple instances stay consistent.",
    ],
}


def ask(question: str, delay: float = 0.05) -> str:
    time.sleep(delay + random.uniform(0, 0.03))
    lowered = question.lower()
    for keyword, responses in MOCK_RESPONSES.items():
        if keyword in lowered:
            return random.choice(responses)
    return random.choice(MOCK_RESPONSES["default"])

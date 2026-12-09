import os
import json
from dataclasses import dataclass
from pydantic import BaseModel
from typing import Literal

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Provider:
    """One provider described as pure DATA (same design as Notebook 1)."""

    name: str
    env_var: str
    is_free: bool
    base_url: str | None
    model: str


PROVIDERS = [
    Provider("OpenAI",     "OPENAI_API_KEY",     False, None,                              "gpt-4o-mini"),
    Provider("Groq",       "GROQ_API_KEY",       True,  "https://api.groq.com/openai/v1", "openai/gpt-oss-120b"),
]


def select_provider() -> Provider:
    for provider in PROVIDERS:
        if os.environ.get(provider.env_var):
            return provider
    expected = ", ".join(p.env_var for p in PROVIDERS)
    raise RuntimeError(f"No provider key set. Add one of {expected} to your .env file.")


def build_client(provider: Provider):
    from openai import OpenAI

    api_key = os.environ[provider.env_var]
    if provider.base_url is None:
        return OpenAI(api_key=api_key)
    return OpenAI(api_key=api_key, base_url=provider.base_url)


def have_any_key() -> bool:
    return any(os.environ.get(p.env_var) for p in PROVIDERS)



def llm_reply(prompt: str, *, max_tokens: int = 1000) -> str:
    """Send one user prompt; return the assistant's text."""
    provider = select_provider()
    client = build_client(provider)
    result = client.chat.completions.create(
        model=provider.model,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
    )
    return result.choices[0].message.content


SYSTEM_PROMPT = """
You are an expert assistant that solves user queries using chain of thought.
You work in different phases -> THINKING (you think about the next step to be executed for the solving the user query) and FINAL_OUTPUT (you output the final answer to the user query).

Rules:
- Reply with ONLY a JSON object -  no other text or comments - in exactly the following shape:

JSON_SCHEMA = 
{
    "content": "your thinking or final output",
    "step_type": "THINKING" | "FINAL_OUTPUT"
}

- Emit one small thinking/plan step at a time until you have the final answer ready.
- When done with your chain of thought for the reasoning, emit the FINAL_OUTPUT step with the final answer.

Example:
Roger has 5 tennis balls. He buys 2 more cans of tennis balls. Each can contains 3 tennis balls. How many tennis balls does Roger have now?

{"step_type": "THINKING", "content": "User wants a total count of tennis balls. In the start Roger has 5 tennis balls. current_count = 5."}
{"step_type": "THINKING", "content": "Roger buys 2 more cans of tennis balls. Each can contains 3 tennis balls. total_cans = 2. total_can_balls = 2 * 3 = 6"}
{"step_type": "THINKING", "content": "Total tennis balls = current_count + total_can_balls"}
{"step_Type": "THINKING", "content": "Total tennis balls = 5 + 6 = 11"}
{"step_type": "FINAL_OUTPUT", "content": "Roger has 11 tennis balls now."}

Please think step by step and emit the steps one by one. For each reply only emit the next step to be executed.
"""

class CotStep(BaseModel):
    """"Step in chain of thought"""

    content : str
    step_type : Literal["THINKING" , "FINAL_OUTPUT"]


def parse_cot_step(raw_reply:str)->CotStep | str:
    """parse a raw reply in CotStep"""
    try:
        parsed = json.loads(raw_reply)
        return CotStep(**parsed)
    except json.JSONDecodeError:
        return f"Invalid JSON : {raw_reply}"


def llm_json_reply(messages : list[dict]) -> str:
    provider = select_provider()
    client = build_client(provider)

    kwargs : dict = {
        "model" : provider.model,
        "max_tokens" : 400,
        "messages" : messages,
        # "response_format" : {
        #     "type" : "json_object"
        # }
    }

    result = client.chat.completions.create(**kwargs)
    return result.choices[0].message.content


class CotAssistant:
    """"An assistant solve user query via cot"""

    def __init__(self):
        self.messages : list[dict] = [{"role" : "system" , "content" : SYSTEM_PROMPT}]
        self.MAX_STEPS = 15
        
    def run(self, user_query: str) -> str:
        self.messages.append({"role": "user", "content": user_query})
        print(f"USER QUERY: {user_query}\n")

        for _ in range(self.MAX_STEPS):
            raw_reply = llm_json_reply(self.messages)
            self.messages.append({"role": "assistant", "content": raw_reply})
            parsed = parse_cot_step(raw_reply)

            if isinstance(parsed, CotStep):
                if parsed.step_type == "THINKING":
                    print(f"THINKING: {parsed.content}\n")
                    continue
                else:
                    print(f"RETURNING {parsed.content}")
                    return parsed.content

        return f"Failed to derive the answer in {self.MAX_STEPS} steps"


assistant = CotAssistant()

Question = "Sonia has 4 books. She has $100 saved and wants to buy more books. Each book costs $20. How many books will Sonia have in total after spending all her money on new books?"

assistant.run(Question)
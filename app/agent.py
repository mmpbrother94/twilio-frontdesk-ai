"""The conversational brain: Google Gemini + tools, for low-latency voice.

One VoiceAgent instance lives per phone call. It keeps the running transcript
and turns caller speech into spoken replies, calling booking tools as needed.

Uses the Google Gen AI SDK (`google-genai`) against the free Gemini Developer
API. The model is configurable with GEMINI_MODEL; the key comes from
GEMINI_API_KEY in the environment (never hard-coded).
"""
from __future__ import annotations

import os
from typing import AsyncIterator

from google import genai
from google.genai import types

from . import booking, notify, prompts

MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
MAX_TOOL_ROUNDS = 5


def _to_schema(input_schema: dict) -> types.Schema:
    """Convert our simple JSON tool schema into a Gemini types.Schema."""
    props = {}
    for name, spec in input_schema.get("properties", {}).items():
        props[name] = types.Schema(
            type=types.Type.STRING, description=spec.get("description")
        )
    return types.Schema(
        type=types.Type.OBJECT,
        properties=props,
        required=input_schema.get("required", []),
    )


def _build_tools() -> list[types.Tool]:
    decls = [
        types.FunctionDeclaration(
            name=t["name"],
            description=t["description"],
            parameters=_to_schema(t["input_schema"]),
        )
        for t in prompts.TOOLS
    ]
    return [types.Tool(function_declarations=decls)]


class VoiceAgent:
    def __init__(self, caller_phone: str | None = None) -> None:
        self.caller_phone = caller_phone or ""
        self.contents: list[types.Content] = []
        # Client reads GEMINI_API_KEY (or GOOGLE_API_KEY) from the environment.
        self._client = genai.Client()
        self._config = types.GenerateContentConfig(
            system_instruction=prompts.system_prompt(),
            tools=_build_tools(),
            temperature=0.6,
        )

    # -- tool dispatch -------------------------------------------------------
    def _run_tool(self, name: str, args: dict) -> dict:
        if name == "check_availability":
            return booking.get_available_slots(
                args.get("date_str", ""), args.get("service_name", "")
            )
        if name == "book_appointment":
            result = booking.book_appointment(
                customer_name=args.get("customer_name", ""),
                phone=self.caller_phone,
                service_name=args.get("service_name", ""),
                date_str=args.get("date_str", ""),
                time_str=args.get("time_str", ""),
            )
            if result.get("ok"):
                notify.send_confirmation_sms(self.caller_phone, result)
            return result
        if name == "cancel_appointment":
            return booking.cancel_appointment(args.get("confirmation_id", ""))
        return {"ok": False, "reason": f"Unknown tool {name}"}

    # -- main entry ----------------------------------------------------------
    async def respond(self, user_text: str) -> AsyncIterator[str]:
        """Yield the spoken reply to one caller utterance."""
        self.contents.append(
            types.Content(role="user", parts=[types.Part.from_text(text=user_text)])
        )

        for _ in range(MAX_TOOL_ROUNDS):
            resp = await self._client.aio.models.generate_content(
                model=MODEL, contents=self.contents, config=self._config
            )

            cand = resp.candidates[0] if resp.candidates else None
            if cand and cand.content:
                self.contents.append(cand.content)  # keep model turn in history

            calls = resp.function_calls or []
            if not calls:
                text = resp.text if cand else None
                if text:
                    yield text
                return

            # Run each requested tool and feed the results back, then loop.
            parts = []
            for call in calls:
                result = self._run_tool(call.name, dict(call.args or {}))
                parts.append(
                    types.Part.from_function_response(
                        name=call.name, response={"result": result}
                    )
                )
            self.contents.append(types.Content(role="user", parts=parts))

        yield " I'm sorry, I'm having a little trouble with that. Could you say it again?"

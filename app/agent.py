"""The conversational brain: Claude + tools, streamed for low-latency voice.

One VoiceAgent instance lives per phone call. It keeps the running transcript
and turns caller speech into spoken replies, calling booking tools as needed.
"""
from __future__ import annotations

import json
import os
from typing import AsyncIterator

from anthropic import AsyncAnthropic

from . import booking, notify, prompts

MODEL = os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5")
MAX_TOKENS = 350
MAX_TOOL_ROUNDS = 5


class VoiceAgent:
    def __init__(self, caller_phone: str | None = None) -> None:
        self.caller_phone = caller_phone or ""
        self.messages: list[dict] = []
        self._system = prompts.system_prompt()
        self._client = AsyncAnthropic()  # reads ANTHROPIC_API_KEY from env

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
        """Yield chunks of the spoken reply to one caller utterance."""
        self.messages.append({"role": "user", "content": user_text})

        for _ in range(MAX_TOOL_ROUNDS):
            assistant_blocks: list[dict] = []
            tool_uses: list[dict] = []

            async with self._client.messages.stream(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                system=self._system,
                tools=prompts.TOOLS,
                messages=self.messages,
            ) as stream:
                async for event in stream:
                    if (
                        event.type == "content_block_delta"
                        and event.delta.type == "text_delta"
                    ):
                        yield event.delta.text
                final = await stream.get_final_message()

            # Rebuild assistant turn (text + any tool_use) for history.
            for block in final.content:
                if block.type == "text":
                    assistant_blocks.append({"type": "text", "text": block.text})
                elif block.type == "tool_use":
                    tu = {
                        "type": "tool_use",
                        "id": block.id,
                        "name": block.name,
                        "input": block.input,
                    }
                    assistant_blocks.append(tu)
                    tool_uses.append(tu)
            self.messages.append({"role": "assistant", "content": assistant_blocks})

            if final.stop_reason != "tool_use":
                return  # text already streamed to the caller

            # Execute tools and feed results back, then loop for the real reply.
            results = []
            for tu in tool_uses:
                result = self._run_tool(tu["name"], tu["input"])
                results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": tu["id"],
                        "content": json.dumps(result),
                    }
                )
            self.messages.append({"role": "user", "content": results})

        yield " I'm sorry, I'm having a little trouble with that. Could you say it again?"

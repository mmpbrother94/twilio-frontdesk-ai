"""Talk to the receptionist in your terminal - no phone or Twilio needed.

Great for developing and for recording a quick logic demo. Requires only
ANTHROPIC_API_KEY to be set (in your shell or .env).

    python -m scripts.chat
"""
import asyncio
import sys

from dotenv import load_dotenv

load_dotenv()

from app import booking  # noqa: E402
from app.agent import VoiceAgent  # noqa: E402


async def main() -> None:
    booking.init_db()
    agent = VoiceAgent(caller_phone="+15550000000")
    print("FrontDesk AI (text mode). Type 'quit' to exit.\n")
    print("Receptionist: Hi, thanks for calling! How can I help?\n")

    loop = asyncio.get_event_loop()
    while True:
        try:
            user = await loop.run_in_executor(None, input, "You: ")
        except (EOFError, KeyboardInterrupt):
            break
        if user.strip().lower() in {"quit", "exit", "bye"}:
            break
        sys.stdout.write("Receptionist: ")
        sys.stdout.flush()
        async for chunk in agent.respond(user):
            sys.stdout.write(chunk)
            sys.stdout.flush()
        print("\n")


if __name__ == "__main__":
    asyncio.run(main())

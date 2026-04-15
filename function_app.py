import logging
import sys
from aiohttp import web
from botbuilder.core import (
    BotFrameworkAdapter,
    BotFrameworkAdapterSettings,
    TurnContext,
)
from botbuilder.schema import Activity
from bot.meeting_bot import MeetingQuizBot
from config import Config

logging.basicConfig(level=logging.INFO, stream=sys.stdout)

# Bot adapter setup (SingleTenant)
settings = BotFrameworkAdapterSettings(
    app_id=Config.APP_ID,
    app_password=Config.APP_PASSWORD,
    channel_auth_tenant=Config.APP_TENANT_ID,
)
adapter = BotFrameworkAdapter(settings)


async def on_error(context: TurnContext, error: Exception):
    logging.error(f"[on_turn_error] unhandled error: {error}", exc_info=True)
    await context.send_activity("Sorry, something went wrong. Please try again.")


adapter.on_turn_error = on_error

bot = MeetingQuizBot()


async def messages(req: web.Request) -> web.Response:
    """Main messaging endpoint for the Teams bot."""
    if "application/json" not in req.headers.get("Content-Type", ""):
        return web.Response(status=415)

    body = await req.json()
    activity = Activity().deserialize(body)
    auth_header = req.headers.get("Authorization", "")

    response = await adapter.process_activity(activity, auth_header, bot.on_turn)

    if response:
        return web.json_response(data=response.body, status=response.status)
    return web.Response(status=201)


async def health(req: web.Request) -> web.Response:
    return web.Response(text="OK")


app = web.Application()
app.router.add_post("/api/messages", messages)
app.router.add_get("/", health)

if __name__ == "__main__":
    web.run_app(app, host="0.0.0.0", port=Config.PORT)

import logging
from botbuilder.core import ActivityHandler, TurnContext, CardFactory
from botbuilder.schema import (
    Attachment,
    ChannelAccount,
)
from bot.transcript_service import TranscriptService
from bot.deck_parser import DeckParser
from bot.question_generator import QuestionGenerator
from bot.cards import build_quiz_card, build_welcome_card
from bot.storage import DeckStorage

logger = logging.getLogger(__name__)


class MeetingQuizBot(ActivityHandler):
    def __init__(self):
        self.transcript_service = TranscriptService()
        self.deck_parser = DeckParser()
        self.question_generator = QuestionGenerator()
        self.deck_storage = DeckStorage()

    # ------------------------------------------------------------------
    # Greet on install / conversation update
    # ------------------------------------------------------------------
    async def on_members_added_activity(
        self, members_added: list[ChannelAccount], turn_context: TurnContext
    ):
        for member in members_added:
            if member.id != turn_context.activity.recipient.id:
                card = build_welcome_card()
                await turn_context.send_activity(
                    CardFactory.adaptive_card(card)
                )

    # ------------------------------------------------------------------
    # Handle incoming messages (deck uploads + commands)
    # ------------------------------------------------------------------
    async def on_message_activity(self, turn_context: TurnContext):
        text = (turn_context.activity.text or "").strip().lower()
        attachments: list[Attachment] = turn_context.activity.attachments or []

        # Handle PowerPoint uploads
        pptx_attachments = [
            a for a in attachments
            if a.content_type
            and (
                "presentationml" in a.content_type
                or (a.name and a.name.endswith(".pptx"))
            )
        ]

        if pptx_attachments:
            await self._handle_deck_upload(turn_context, pptx_attachments)
            return

        # Commands
        if text in ("help", "hi", "hello"):
            card = build_welcome_card()
            await turn_context.send_activity(
                CardFactory.adaptive_card(card)
            )
        elif text == "list decks":
            await self._list_decks(turn_context)
        elif text.startswith("generate quiz"):
            await self._generate_quiz_on_demand(turn_context)
        else:
            await turn_context.send_activity(
                "Upload a **.pptx** deck, or say **help** / **generate quiz**."
            )

    # ------------------------------------------------------------------
    # Meeting lifecycle – fires when a Teams meeting ends
    # ------------------------------------------------------------------
    async def on_teams_meeting_end_event(self, turn_context: TurnContext):
        """Triggered automatically when a Teams meeting ends."""
        meeting = turn_context.activity.value or {}
        meeting_id = meeting.get("meetingId") or self._extract_meeting_id(
            turn_context
        )
        conversation_id = turn_context.activity.conversation.id

        logger.info("Meeting ended: %s", meeting_id)

        await turn_context.send_activity("Meeting ended — generating your quiz...")

        try:
            # 1. Fetch transcript
            transcript_text = await self.transcript_service.get_transcript(
                meeting_id
            )
            if not transcript_text:
                await turn_context.send_activity(
                    "No transcript found for this meeting. "
                    "Make sure transcription was enabled."
                )
                return

            # 2. Retrieve stored deck content for this conversation
            deck_content = await self.deck_storage.get_deck_content(conversation_id)

            # 3. Generate questions
            questions = await self.question_generator.generate(
                transcript=transcript_text,
                deck_text=deck_content,
            )

            # 4. Send Adaptive Card quiz
            card = build_quiz_card(questions)
            await turn_context.send_activity(
                CardFactory.adaptive_card(card)
            )

        except Exception:
            logger.exception("Failed to generate quiz")
            await turn_context.send_activity(
                "Something went wrong generating the quiz. Please try **generate quiz** manually."
            )

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------
    async def _handle_deck_upload(
        self, turn_context: TurnContext, attachments: list[Attachment]
    ):
        conversation_id = turn_context.activity.conversation.id

        for attachment in attachments:
            file_url = attachment.content_url
            filename = attachment.name or "deck.pptx"

            # Download the file from Teams
            file_bytes = await self.transcript_service.download_file(file_url)
            if not file_bytes:
                await turn_context.send_activity(
                    f"Could not download **{filename}**."
                )
                continue

            # Parse the deck
            slides_text = self.deck_parser.parse(file_bytes)

            # Store for later
            await self.deck_storage.save_deck(
                conversation_id=conversation_id,
                filename=filename,
                content=slides_text,
            )

            slide_count = slides_text.count("--- Slide")
            await turn_context.send_activity(
                f"Saved **{filename}** ({slide_count} slides). "
                "I'll use it to generate questions when the meeting ends."
            )

    async def _list_decks(self, turn_context: TurnContext):
        conversation_id = turn_context.activity.conversation.id
        names = await self.deck_storage.list_decks(conversation_id)
        if names:
            listing = "\n".join(f"- {n}" for n in names)
            await turn_context.send_activity(f"Stored decks:\n{listing}")
        else:
            await turn_context.send_activity("No decks uploaded yet.")

    async def _generate_quiz_on_demand(self, turn_context: TurnContext):
        """Manual quiz generation using stored decks (no transcript)."""
        conversation_id = turn_context.activity.conversation.id
        deck_content = await self.deck_storage.get_deck_content(conversation_id)

        if not deck_content:
            await turn_context.send_activity(
                "No decks found. Upload a **.pptx** file first."
            )
            return

        await turn_context.send_activity("Generating quiz from your decks...")

        questions = await self.question_generator.generate(
            transcript=None,
            deck_text=deck_content,
        )
        card = build_quiz_card(questions)
        await turn_context.send_activity(
            CardFactory.adaptive_card(card)
        )

    @staticmethod
    def _extract_meeting_id(turn_context: TurnContext) -> str | None:
        channel_data = turn_context.activity.channel_data or {}
        meeting_info = channel_data.get("meeting", {})
        return meeting_info.get("id")

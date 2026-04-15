"""Adaptive Card builders for the Meeting Quiz Bot."""


def build_welcome_card() -> dict:
    """Card shown when the bot is installed or user says 'help'."""
    return {
        "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
        "type": "AdaptiveCard",
        "version": "1.5",
        "body": [
            {
                "type": "TextBlock",
                "text": "Meeting Quiz Bot",
                "size": "Large",
                "weight": "Bolder",
            },
            {
                "type": "TextBlock",
                "text": (
                    "I generate quiz questions from your meeting transcripts "
                    "and presentation decks."
                ),
                "wrap": True,
            },
            {
                "type": "TextBlock",
                "text": "**How to use:**",
                "wrap": True,
            },
            {
                "type": "TextBlock",
                "text": (
                    "1. **Upload a .pptx deck** — I'll store its content.\n"
                    "2. **Run your meeting** with transcription enabled.\n"
                    "3. **When the meeting ends**, I'll automatically generate "
                    "a quiz from the transcript + deck.\n"
                    "4. Say **generate quiz** anytime to make a quiz from stored decks."
                ),
                "wrap": True,
            },
            {
                "type": "TextBlock",
                "text": "Commands: **help** · **list decks** · **generate quiz**",
                "wrap": True,
                "isSubtle": True,
            },
        ],
    }


def build_quiz_card(questions: list[dict]) -> dict:
    """
    Build an Adaptive Card that displays quiz questions with radio-button choices.

    Each question dict has:
      - question: str
      - options: list[str]  (4 items, A-D)
      - answer: str          (letter A-D)
    """
    if not questions:
        return {
            "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
            "type": "AdaptiveCard",
            "version": "1.5",
            "body": [
                {
                    "type": "TextBlock",
                    "text": "Could not generate questions. Try again later.",
                    "wrap": True,
                }
            ],
        }

    body: list[dict] = [
        {
            "type": "TextBlock",
            "text": "Meeting Quiz",
            "size": "Large",
            "weight": "Bolder",
        },
        {
            "type": "TextBlock",
            "text": "Test your understanding of the meeting. Pick the best answer for each question.",
            "wrap": True,
            "isSubtle": True,
        },
    ]

    letters = ["A", "B", "C", "D"]

    for idx, q in enumerate(questions, start=1):
        # Question header
        body.append(
            {
                "type": "TextBlock",
                "text": f"**Q{idx}.** {q['question']}",
                "wrap": True,
                "spacing": "Medium",
            }
        )
        # Radio choices
        body.append(
            {
                "type": "Input.ChoiceSet",
                "id": f"q{idx}",
                "style": "expanded",
                "choices": [
                    {"title": f"{letters[i]}. {opt}", "value": letters[i]}
                    for i, opt in enumerate(q["options"])
                ],
            }
        )

    # Submit button
    body.append(
        {
            "type": "ActionSet",
            "actions": [
                {
                    "type": "Action.Submit",
                    "title": "Check Answers",
                    "data": {
                        "action": "check_quiz",
                        "answers": {
                            f"q{idx}": q["answer"]
                            for idx, q in enumerate(questions, start=1)
                        },
                    },
                }
            ],
        }
    )

    return {
        "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
        "type": "AdaptiveCard",
        "version": "1.5",
        "body": body,
    }

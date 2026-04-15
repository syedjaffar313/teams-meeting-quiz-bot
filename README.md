# Teams Meeting Quiz Bot

A Microsoft Teams bot that automatically generates quiz questions when a meeting ends, using the meeting transcript and uploaded presentation decks.

## How It Works

1. **Upload a `.pptx` deck** to the bot in a Teams chat — it parses slides and stores the content
2. **Run your meeting** with transcription enabled
3. **Meeting ends** → the bot fetches the transcript via Graph API, combines it with stored deck content, and calls Azure OpenAI
4. **Adaptive Card quiz** is sent with 5 multiple-choice questions and a "Check Answers" button
5. Say **`generate quiz`** anytime to generate a quiz from stored decks alone

## Architecture

```
Python 3.11+ / Azure Functions v2
├── function_app.py              # HTTP trigger — bot messaging endpoint
├── config.py                    # Environment variable config
├── bot/
│   ├── meeting_bot.py           # Core bot logic (uploads, meeting events, commands)
│   ├── transcript_service.py    # Microsoft Graph API — transcript retrieval
│   ├── deck_parser.py           # python-pptx — slide text extraction
│   ├── question_generator.py    # Azure OpenAI — MCQ generation
│   ├── cards.py                 # Adaptive Card templates (welcome + quiz)
│   └── storage.py               # Azure Blob Storage for deck persistence
├── appPackage/
│   └── manifest.json            # Teams app manifest for sideloading
```

## Prerequisites

- Python 3.11+
- [Azure Functions Core Tools](https://learn.microsoft.com/azure/azure-functions/functions-run-local)
- An [Azure AD App Registration](https://learn.microsoft.com/azure/bot-service/bot-service-quickstart-registration) with:
  - `OnlineMeetingTranscript.Read.All` (application permission)
  - `OnlineMeeting.Read.All` (application permission)
- An [Azure Bot Service](https://learn.microsoft.com/azure/bot-service/abs-quickstart) resource
- An [Azure OpenAI](https://learn.microsoft.com/azure/ai-services/openai/overview) resource with a `gpt-4o` deployment
- An [Azure Storage Account](https://learn.microsoft.com/azure/storage/common/storage-account-create) (or use local memory for dev)

## Setup

### 1. Clone and install dependencies

```bash
git clone https://github.com/syedjaffar313/teams-meeting-quiz-bot.git
cd teams-meeting-quiz-bot
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
```

### 2. Configure environment

Copy `local.settings.example.json` to `local.settings.json` and fill in your values:

| Variable | Description |
|---|---|
| `MicrosoftAppId` | Bot's Azure AD app (client) ID |
| `MicrosoftAppPassword` | Bot's client secret |
| `MicrosoftAppTenantId` | Your Azure AD tenant ID |
| `AzureOpenAIEndpoint` | `https://<resource>.openai.azure.com/` |
| `AzureOpenAIKey` | Azure OpenAI API key |
| `AzureOpenAIDeployment` | Deployment name (default: `gpt-4o`) |
| `AzureStorageConnectionString` | Blob storage connection string |

### 3. Run locally

```bash
func start
```

Use [dev tunnels](https://learn.microsoft.com/azure/developer/dev-tunnels/) or ngrok to expose the local endpoint, then set the bot's messaging endpoint to `https://<tunnel>/api/messages`.

### 4. Deploy to Azure

```bash
func azure functionapp publish <your-function-app-name>
```

### 5. Sideload in Teams

1. Add 32×32 `outline.png` and 192×192 `color.png` icons to `appPackage/`
2. Replace `{{MicrosoftAppId}}` in `manifest.json` with your actual app ID
3. Zip the `appPackage/` folder
4. Upload via Teams Admin Center or sideload in a chat

## Bot Commands

| Command | Description |
|---|---|
| `help` | Show usage instructions |
| `list decks` | List uploaded presentation decks |
| `generate quiz` | Generate a quiz from stored decks (no meeting required) |

## License

MIT

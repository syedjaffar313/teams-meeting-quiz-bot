import os


class Config:
    PORT = int(os.environ.get("PORT", "8000"))
    APP_ID = os.environ.get("MicrosoftAppId", "")
    APP_PASSWORD = os.environ.get("MicrosoftAppPassword", "")
    APP_TENANT_ID = os.environ.get("MicrosoftAppTenantId", "")

    # Azure OpenAI (uses DefaultAzureCredential — no API key needed)
    AZURE_OPENAI_ENDPOINT = os.environ.get("AzureOpenAIEndpoint", "")
    AZURE_OPENAI_DEPLOYMENT = os.environ.get("AzureOpenAIDeployment", "gpt-4o")
    AZURE_OPENAI_API_VERSION = os.environ.get("AzureOpenAIApiVersion", "2024-12-01-preview")

    # Azure Blob Storage (uses DefaultAzureCredential)
    AZURE_STORAGE_ACCOUNT_URL = os.environ.get(
        "AzureStorageAccountUrl", "https://meetingquizbotstore.blob.core.windows.net/"
    )
    BLOB_CONTAINER_NAME = os.environ.get("BlobContainerName", "meeting-decks")

    # Graph API scopes
    GRAPH_API_BASE = "https://graph.microsoft.com/v1.0"

import os


class Config:
    PORT = 3978
    APP_ID = os.environ.get("MicrosoftAppId", "")
    APP_PASSWORD = os.environ.get("MicrosoftAppPassword", "")
    APP_TENANT_ID = os.environ.get("MicrosoftAppTenantId", "")

    # Azure OpenAI
    AZURE_OPENAI_ENDPOINT = os.environ.get("AzureOpenAIEndpoint", "")
    AZURE_OPENAI_KEY = os.environ.get("AzureOpenAIKey", "")
    AZURE_OPENAI_DEPLOYMENT = os.environ.get("AzureOpenAIDeployment", "gpt-4o")
    AZURE_OPENAI_API_VERSION = os.environ.get("AzureOpenAIApiVersion", "2024-06-01")

    # Azure Blob Storage for deck persistence
    AZURE_STORAGE_CONNECTION_STRING = os.environ.get("AzureStorageConnectionString", "")
    BLOB_CONTAINER_NAME = os.environ.get("BlobContainerName", "meeting-decks")

    # Graph API scopes
    GRAPH_API_BASE = "https://graph.microsoft.com/v1.0"

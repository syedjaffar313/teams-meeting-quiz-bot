import io
import json
import logging
from azure.identity import DefaultAzureCredential
from azure.storage.blob import ContainerClient
from config import Config

logger = logging.getLogger(__name__)


class DeckStorage:
    """
    Persist parsed deck text in Azure Blob Storage.

    Blob naming: {conversation_id}/{filename}.json
    Each blob stores: {"filename": "...", "content": "...parsed slide text..."}
    """

    def __init__(self):
        if Config.AZURE_STORAGE_ACCOUNT_URL:
            credential = DefaultAzureCredential()
            self._container = ContainerClient(
                account_url=Config.AZURE_STORAGE_ACCOUNT_URL,
                container_name=Config.BLOB_CONTAINER_NAME,
                credential=credential,
            )
            # Ensure the container exists
            try:
                self._container.create_container()
            except Exception:
                pass  # Already exists
        else:
            # Fallback: in-memory dict for local development
            logger.warning("No Azure Storage configured — using in-memory deck store")
            self._container = None
            self._mem: dict[str, dict[str, str]] = {}

    # ------------------------------------------------------------------
    # Save
    # ------------------------------------------------------------------
    async def save_deck(
        self, conversation_id: str, filename: str, content: str
    ) -> None:
        safe_conv = _sanitize(conversation_id)
        safe_name = _sanitize(filename)
        blob_name = f"{safe_conv}/{safe_name}.json"
        payload = json.dumps({"filename": filename, "content": content})

        if self._container:
            self._container.upload_blob(
                name=blob_name, data=payload, overwrite=True
            )
        else:
            self._mem.setdefault(safe_conv, {})[safe_name] = payload

    # ------------------------------------------------------------------
    # Retrieve all deck content for a conversation
    # ------------------------------------------------------------------
    async def get_deck_content(self, conversation_id: str) -> str | None:
        safe_conv = _sanitize(conversation_id)

        if self._container:
            blobs = self._container.list_blobs(name_starts_with=f"{safe_conv}/")
            parts: list[str] = []
            for blob in blobs:
                data = (
                    self._container.download_blob(blob.name)
                    .readall()
                    .decode("utf-8")
                )
                record = json.loads(data)
                parts.append(
                    f"## {record['filename']}\n{record['content']}"
                )
            return "\n\n".join(parts) if parts else None
        else:
            entries = self._mem.get(safe_conv, {})
            if not entries:
                return None
            parts = []
            for payload in entries.values():
                record = json.loads(payload)
                parts.append(
                    f"## {record['filename']}\n{record['content']}"
                )
            return "\n\n".join(parts)

    # ------------------------------------------------------------------
    # List deck names
    # ------------------------------------------------------------------
    async def list_decks(self, conversation_id: str) -> list[str]:
        safe_conv = _sanitize(conversation_id)

        if self._container:
            blobs = self._container.list_blobs(name_starts_with=f"{safe_conv}/")
            names: list[str] = []
            for blob in blobs:
                data = (
                    self._container.download_blob(blob.name)
                    .readall()
                    .decode("utf-8")
                )
                record = json.loads(data)
                names.append(record["filename"])
            return names
        else:
            entries = self._mem.get(safe_conv, {})
            return [
                json.loads(v)["filename"] for v in entries.values()
            ]


def _sanitize(value: str) -> str:
    """Sanitize a string for use as a blob path segment."""
    # Replace characters not safe for blob names
    return "".join(c if c.isalnum() or c in "-_." else "_" for c in value)

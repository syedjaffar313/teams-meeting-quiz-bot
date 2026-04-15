import logging
import httpx
from msal import ConfidentialClientApplication
from config import Config

logger = logging.getLogger(__name__)

# Scopes for app-only Graph API access
_GRAPH_SCOPES = ["https://graph.microsoft.com/.default"]


class TranscriptService:
    """Fetches meeting transcripts and downloads files via Microsoft Graph."""

    def __init__(self):
        self._msal_app = ConfidentialClientApplication(
            client_id=Config.APP_ID,
            client_credential=Config.APP_PASSWORD,
            authority=f"https://login.microsoftonline.com/{Config.APP_TENANT_ID}",
        )

    # ------------------------------------------------------------------
    # Token acquisition (app-only / client-credentials)
    # ------------------------------------------------------------------
    async def _get_token(self) -> str:
        result = self._msal_app.acquire_token_for_client(scopes=_GRAPH_SCOPES)
        if "access_token" in result:
            return result["access_token"]
        raise RuntimeError(
            f"Could not acquire Graph token: {result.get('error_description')}"
        )

    # ------------------------------------------------------------------
    # Transcript retrieval
    # ------------------------------------------------------------------
    async def get_transcript(self, meeting_id: str) -> str | None:
        """
        Fetch the meeting transcript text for a given online meeting ID.

        Uses:
          GET /communications/onlineMeetings/{meetingId}/transcripts
          GET .../transcripts/{id}/content?$format=text/vtt

        Returns the full transcript as plain text, or None.
        """
        token = await self._get_token()
        headers = {"Authorization": f"Bearer {token}"}

        async with httpx.AsyncClient(timeout=30) as client:
            # Step 1: list transcripts for the meeting
            list_url = (
                f"{Config.GRAPH_API_BASE}"
                f"/communications/onlineMeetings/{meeting_id}/transcripts"
            )
            resp = await client.get(list_url, headers=headers)

            if resp.status_code != 200:
                logger.warning(
                    "Failed to list transcripts (HTTP %s): %s",
                    resp.status_code,
                    resp.text,
                )
                return None

            transcripts = resp.json().get("value", [])
            if not transcripts:
                return None

            # Take the latest transcript
            transcript_id = transcripts[-1]["id"]

            # Step 2: get transcript content as text/vtt
            content_url = (
                f"{Config.GRAPH_API_BASE}"
                f"/communications/onlineMeetings/{meeting_id}"
                f"/transcripts/{transcript_id}/content"
            )
            resp = await client.get(
                content_url,
                headers={**headers, "Accept": "text/vtt"},
                params={"$format": "text/vtt"},
            )

            if resp.status_code != 200:
                logger.warning(
                    "Failed to fetch transcript content (HTTP %s)", resp.status_code
                )
                return None

            # Strip VTT headers and timestamps, keep speaker text
            return self._parse_vtt(resp.text)

    # ------------------------------------------------------------------
    # File download helper (for deck attachments from Teams)
    # ------------------------------------------------------------------
    async def download_file(self, url: str) -> bytes | None:
        """Download a file from a Teams attachment URL."""
        token = await self._get_token()
        headers = {"Authorization": f"Bearer {token}"}

        async with httpx.AsyncClient(timeout=60, follow_redirects=True) as client:
            resp = await client.get(url, headers=headers)
            if resp.status_code == 200:
                return resp.content
            logger.warning("File download failed (HTTP %s): %s", resp.status_code, url)
            return None

    # ------------------------------------------------------------------
    # VTT parsing
    # ------------------------------------------------------------------
    @staticmethod
    def _parse_vtt(vtt_text: str) -> str:
        """
        Convert WebVTT content into a plain-text transcript.
        Extracts 'Speaker: text' lines, ignoring timestamps.
        """
        lines: list[str] = []
        for line in vtt_text.splitlines():
            stripped = line.strip()
            # Skip empty lines, WEBVTT header, NOTE lines, and timestamp lines
            if (
                not stripped
                or stripped.startswith("WEBVTT")
                or stripped.startswith("NOTE")
                or "-->" in stripped
                or stripped.isdigit()
            ):
                continue
            lines.append(stripped)

        return "\n".join(lines)

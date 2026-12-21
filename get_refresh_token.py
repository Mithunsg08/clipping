"""Run once on your computer to get a YouTube refresh token.
Needs client_secret.json (OAuth 'Desktop app' credentials) in this folder."""
from google_auth_oauthlib.flow import InstalledAppFlow

flow = InstalledAppFlow.from_client_secrets_file(
    "client_secret.json", ["https://www.googleapis.com/auth/youtube.upload"]
)
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
print("\nREFRESH TOKEN (save as GitHub secret YT_REFRESH_TOKEN):\n", creds.refresh_token)

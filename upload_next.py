"""Upload the oldest clip in queue/ to YouTube (as a Short), then remove it."""
import csv, datetime, glob, json, os

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload


def youtube():
    creds = Credentials(
        None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    creds.refresh(Request())
    return build("youtube", "v3", credentials=creds)


def main():
    files = sorted(glob.glob("queue/*.mp4"))
    if not files:
        print("Queue is empty.")
        return
    path = files[0]
    base = os.path.splitext(path)[0]
    meta = {}
    if os.path.exists(base + ".json"):
        with open(base + ".json", encoding="utf-8") as f:
            meta = json.load(f)

    title = (meta.get("title") or os.path.basename(base).replace("_", " ").replace("-", " "))[:100]
    desc = meta.get("description", "")
    if "#shorts" not in desc.lower():
        desc += "\n\n#Shorts"

    body = {
        "snippet": {
            "title": title,
            "description": desc,
            "tags": meta.get("tags", []),
            "categoryId": "24",
        },
        "status": {
            "privacyStatus": os.environ.get("PRIVACY", "public"),
            "selfDeclaredMadeForKids": False,
        },
    }
    req = youtube().videos().insert(
        part="snippet,status",
        body=body,
        media_body=MediaFileUpload(path, chunksize=-1, resumable=True),
    )
    resp = None
    try:
        while resp is None:
            _, resp = req.next_chunk()
    except HttpError as e:
        if "quotaExceeded" in str(e) or "uploadLimitExceeded" in str(e):
            print("YouTube daily upload limit reached. Clip stays in the queue; will retry later.")
            return
        raise
    vid = resp["id"]
    print("Uploaded:", f"https://youtube.com/shorts/{vid}")

    with open("posted.csv", "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow([datetime.datetime.utcnow().isoformat(), title, vid])
    os.remove(path)
    if os.path.exists(base + ".json"):
        os.remove(base + ".json")


if __name__ == "__main__":
    main()

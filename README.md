# Clipper bot: link in, Shorts out

Flow: sources.txt -> auto-cut clips in queue/ -> scheduled YouTube upload -> clip deleted.

## Daily use
1. Edit `sources.txt` on GitHub and add a line:
   direct video link | title | description | tags | number of clips
2. Saving the file starts "Make clips from sources". It downloads the video,
   picks the best moments and cuts vertical clips, with a title and description for each,
   and saves them in `queue/`. Handled lines move to `done.txt` (or `failed.txt`).
3. Every 4 hours (and right after new clips are made) "Upload next clip" posts the oldest clip as a Short with its
   title, description and tags, logs it in `posted.csv`, and deletes it from `queue/`.

## Source links
Use a DIRECT link to a video file you are allowed to use (for example footage the
campaign gives you). Dropbox: end the link with ?dl=1. YouTube page links are not
supported: downloading from YouTube breaks its terms and gets blocked on GitHub.

## One-time setup
1. Private GitHub repo with these files.
2. Google Cloud: enable YouTube Data API v3, OAuth consent screen "In production",
   Desktop-app OAuth client saved as client_secret.json (never commit it).
3. On a computer run `python get_refresh_token.py`, sign in as the channel.
4. Repo secrets: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.

## Limits
- YouTube quota: about 6 uploads/day by default. Use cron "0 */4 * * *" or request more.
- Unverified API projects may be forced to private until audited.
- Deleted clips stay in git history, so the repo slowly grows. Start a fresh repo near 1 GB.
- Clips are chosen by loud moments, not by understanding the video. Titles come from your template.
- Check every clip against the campaign rules.

## Free mode and optional smart picking
Default (free): titles/descriptions come from the words spoken in each clip.
Optional paid upgrade: add a repo secret ANTHROPIC_API_KEY (from console.anthropic.com; billed separately).
Then prepare_clips.py transcribes the audio with faster-whisper and Claude picks the
best 15-45s moments and writes titles and descriptions. Without the key, or if it
fails, it falls back to the loudest moments and your title template.

## Staying free
- GitHub Actions: a private repo gets 2,000 free minutes/month (enough for the 4-hour
  schedule plus about 90 hours of source video). Public repos are unlimited, but the queue is public.
- YouTube API: free, but the default quota is ~6 uploads/day, so the schedule is every 4 hours.
  Extra runs stop cleanly and keep the clip queued.

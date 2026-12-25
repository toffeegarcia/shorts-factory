# Shorts Factory

Makes one narrated YouTube Short a day. Nothing is published until you approve it.

**How it runs:** news feeds → Gemini writes and fact-checks → Kokoro narrates → Pexels footage → you comment `approve` → Zapier uploads.

## Setup

1. **Repository.** Put these files in a **public** GitHub repository, on the `main` branch. Public keeps the
   automation free and lets Zapier fetch the video. Anyone can view the files and draft videos, but not your keys.
2. **Two free keys.** Get one at https://aistudio.google.com/apikey (don't turn on billing) and one at https://www.pexels.com/api/.
3. **Save them** in the repository: Settings → Secrets and variables → Actions → New repository secret.
   Names: `GEMINI_API_KEY` and `PEXELS_API_KEY`. Never put a key in a file.
4. **First video.** Actions → Make a video → Run workflow. It then appears under Issues. Watch it, then comment `approve`.
5. **Connect YouTube.** In Zapier (free plan), create a Zap:
   - Trigger: **RSS by Zapier → New Item in Feed**, with `https://raw.githubusercontent.com/YOUR-NAME/YOUR-REPO/main/feed.xml`
   - Action: **YouTube → Upload Video**. Title = item title, Description = item description, Video = enclosure URL (or link).
   - Set privacy to **Unlisted** for the test. If the video plays from its link, switch to **Public** and turn the Zap on.

## Daily use

GitHub notifies you of each new video. Comment `approve`, `approve: Better title`, or `reject`.

## Changing things

- Topics, feeds, voice, length: `config.yaml`
- Time of day: the `cron` lines in `.github/workflows/make-video.yml` (in UTC; Manila is UTC+8). There are several
  because GitHub's timer can skip; only the first one each day makes a video
- Music: add a track you have the rights to as `assets/music.mp3`

## If something breaks

Open the failed run under Actions; the last lines give the reason.
- *No Gemini model answered*: check the key, or update `gemini_models` in `config.yaml`.
- *No fresh stories*: run it with another topic.
- *Permission denied on push*: Settings → Actions → General → Workflow permissions → Read and write.

## Keeping the channel safe

YouTube does not pay for mass-produced or template-style videos. Read each script, reject weak ones, and add your own angle.
Shorts here use only stock footage. Do not add match clips or broadcast footage you have no rights to.

Credits: Kokoro voice (Apache 2.0), kokoro-onnx (MIT), Poppins font (OFL), footage from Pexels.

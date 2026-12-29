# Free YouTube Agent (approval-first)

A GitHub Actions + Python starter that researches a topic, drafts a script, creates a narrated video with FFmpeg, creates a thumbnail, writes SEO metadata, and stores the finished package as a GitHub Actions artifact for human review. It **does not publish automatically**. You approve the video, then run the separate upload workflow.

## Reality and limits
- GitHub Actions is an orchestrator, not a free GPU or a video-generation model.
- Gemini API free-tier availability/quotas vary by account, region and time. Without `GEMINI_API_KEY`, the project uses a built-in niche brief and deterministic draft template; quality is lower.
- TTS uses `edge-tts` (unofficial Microsoft Edge speech endpoint). It is free but not a guaranteed/contracted API and can change or rate-limit.
- Video uses royalty-free Wikimedia Commons images fetched per topic. Check each file's licence/attribution before publishing. The generated video is a simple narrated slideshow, not cinematic footage.
- YouTube Data API upload quota and OAuth verification restrictions apply. New/unverified API projects may have uploads restricted to private until the project passes YouTube's audit. Check current Google/YouTube documentation.
- No service can guarantee monetization or earnings. Avoid repetitive, mass-produced videos; add original research, analysis and human review.

## Project structure
```
.github/workflows/
  build.yml          # daily build, artifact for approval
  upload.yml         # manual upload after approval
src/
  agent.py           # research, Gemini drafting, media, TTS, render, SEO
  youtube_upload.py  # OAuth and YouTube upload
config.json
requirements.txt
```

## Setup from Android
1. Create a **public** GitHub repository (e.g. `yt-agentic-studio`). Public repo Actions standard runners are free within GitHub's published limits. Keep this repository free of client/private material.
2. Upload these files preserving paths.
3. In repository **Settings → Secrets and variables → Actions → New repository secret**, add:
   - `GEMINI_API_KEY` (optional; create a free Gemini API key in Google AI Studio if your account has free-tier access).
   - `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN` (required only for upload).
4. Google Cloud Console: create/select project → enable **YouTube Data API v3** → configure OAuth consent screen → create OAuth Client ID of type **Desktop app**. Download client JSON and use the `client_id` and `client_secret` values as secrets.
5. Generate refresh token on an Android device using a trusted local Python environment (e.g. Termux) or a computer. Install dependencies and run:
   ```
   python src/youtube_upload.py --auth
   ```
   Paste the client ID and secret when prompted if not already set; complete Google's browser consent and copy the refresh token printed. Store it as `YOUTUBE_REFRESH_TOKEN`. Never commit `token.json`, OAuth JSON or secrets.
   If the OAuth flow cannot open a browser in your Android Python environment, use Google's OAuth Playground only if configured with your own OAuth client and offline access; do not paste credentials into third-party sites.
6. Edit `config.json` to set channel language, region, output formats and daily schedule. Default topic strategy is "AI tools and practical digital skills for small businesses and students" as a testable niche, not a promise of high RPM.
7. Actions → Build daily videos → Run workflow. The build workflow runs daily at 03:30 UTC (09:00 IST). It creates one Short and one long video draft (2 total) and stores them as an artifact for 7 days.
8. Review artifact manually. To upload: Actions → Upload approved video → Run workflow. Enter the build run ID, choose the artifact, then enter the path under `output/` (for example `output/20261229_093000_short.mp4`) and its matching metadata JSON path. Set privacy `private`, `unlisted`, or `public`. Default is `private`. Only use `public` after review.

## Approval and upload
Build never uploads. Upload is a separate manual workflow dispatch and only uploads the exact selected video after you trigger it. A public upload is not recommended until factual, copyright, voice and thumbnail checks are complete.

## Free niche choice
Initial hypothesis: **practical AI tools, digital skills and online-work education for Indian students and small businesses**, with Hindi/Hinglish narration and English keywords where relevant. It is evergreen and can support Shorts plus explainers, but competition is high. Validate with 2–3 weeks of original videos; do not assume it is the most profitable niche.

## Safety
- Do not use celebrity voices or impersonation.
- Use only media you have rights to use. Wikimedia search results can include restrictive licences; inspect the file page and provide attribution where required.
- Do not make fabricated income, legal, medical or financial claims.
- Keep upload privacy private/unlisted until manually approved.

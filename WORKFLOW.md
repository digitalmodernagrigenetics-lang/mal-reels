# Daily testimonial reel — workflow (Modern Agrigenetics, @modernagrigenetics)

Run from the repo root. Everything needed is in this repo.

## Files
- `raw/` — original testimonial videos/photos from the company.
- `queue.json` — one entry per day: file, farmer, state, products (Hindi + English), kind, hook. Names here came from file names and may be wrong: the transcript is the truth.
- `posted.json` — what is already on Instagram (`day`, `media_id`, `date`). The next item is the smallest `day` in queue.json that is not in posted.json.
- `cuts.json` — per day: kept segments (source seconds) and subtitles (output seconds).
- `tools/reel_maker.py` — `python3 tools/reel_maker.py <day> cut` makes the short full-screen reel (videos); `python3 tools/reel_maker.py <day>` makes the classic version (use this for photos `.jpg`).
- `tools/make_cuts.py` — builds the cuts.json entry from a Scribe word list + chosen segments.
- Output: `out/dayNN.mp4` + `out/dayNN_caption.txt`. Public URL after push:
  `https://raw.githubusercontent.com/digitalmodernagrigenetics-lang/mal-reels/main/out/dayNN.mp4`
- Keep every MP4 under 95 MB (GitHub limit 100 MB); the encoder already caps the bitrate.

## Style the client approved (day 1)
- 9:16 full screen, only the main part: problem → product used → result (what the farmer says changed) → comparison with untreated (if any) → farmer's recommendation. Target 35–70 s.
- Cut: greetings, introductions, village/address detail, ANY phone number, unclear dosage talk, thank-yous, dead air.
- Hook (first 3 s) taken from the farmer's own words, e.g. "10 दिन में कीड़ा साफ, पत्तों में चमक!". Never claim anything the farmer did not say.
- Hindi subtitles, name + place + products chip at the bottom, 3 s end card with contact.
- No Instagram AI label for real testimonials.

## Steps for a video day
1. `ffmpeg -i raw/<file> -vn -ac 1 -ar 22050 -b:a 64k audio/dayNN.mp3`, commit + push.
2. ElevenLabs: `creative_attach_reference_file` with the raw URL of `audio/dayNN.mp3` on flow `68QUdBIEFqPVNKf5uCH4`, then `creative_transcribe_audio` (eleven_scribe_v1, connect_from that node). Poll `creative_get_flow_run_status` (save result to file) until done; save `transcripts[0].words` to a json file.
3. Read the transcript. Fix the queue.json entry (real farmer name, district/state, crop, products), write a hook from the farmer's words.
4. Choose segments by word timestamps (pad ~0.15 s), run `python3 tools/make_cuts.py NN words.json "s-e,s-e,..."`.
5. `python3 tools/reel_maker.py NN cut`, look at 5–6 stills, fix if needed.
6. Commit + push `out/dayNN.mp4`, caption, cuts.json, queue.json.
7. Send the client the video (SendUserFile) and a message with: farmer, what was kept/cut, the caption, and the question "क्या मैं इसे 12 बजे @modernagrigenetics पर पोस्ट कर दूँ?".
8. Post ONLY after the client says yes: Windsor `execute_action` connector `instagram`, account `17841442584183231`, action `create_video_post`, params `{video_url, caption, share_to_feed: true}`. Then add the day to posted.json, commit + push.

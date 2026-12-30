# Status

30 December 2026

## Done

- Pipeline from a slide file to a table of nuclei, a heatmap and a summary, with resume after a stop.
- 20 of 39 usable Ki-67 biopsies scored (896,347 nuclei), 11 used in the main results (541,414 nuclei, 247,180 tumour-like), four rechecks.
- Counter checked on labelled tiles, tumour filter checked on slides it had not seen.
- Web demo with three slides, zoom, heatmap, own fields, a blind mode and the measured results.
- Lesson, sources, licences, deploy steps.
- Two independent reviews by a second agent, findings fixed.

## Changed along the way

- **Sample size.** The first 20 slides of a fixed random order, not the planned 24, to save computing time.
- **Haze rule.** Added after a hotspot of 95% on bau-25 turned out to be brown haze. Such places are now left out on every slide.

## Not done

- No pathologist has looked at the counts or the hotspots. Some hottest fields sit at the tissue edge with few cells.
- The page has not been opened in a real browser. Look at it on a phone and on a computer before sharing it.
- Deployed at https://digital-pathology-slide-heatmap.vercel.app.
- 19 usable slides of the set are not scored.
- The code has no licence yet. The owner chooses.

## Next

1. Ask a pathologist to mark tumour and count a few fields on the demo slides.
2. Add surgical pieces and a second hospital.
3. Test the hotspot and the average against outcome, on slides with follow-up.

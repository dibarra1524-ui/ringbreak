# Ringbreak: master index (read first, every run)

Code-made physics-loop videos. Instagram/TikTok @ringbreakloops, YouTube (long-form relax loops).

## Rules since the 12/2026 reset
- EVERY post carries a paid campaign. Music campaigns: the 5 morning cuts (campaign/<date>/, David adds the
  official sound in the app). Brand "any video" campaigns: the automatic daily post, only when brand.py active
  is not "none" (campaign/brands.json, kept current by the scout).
- Recipes are LOCKED to the 30-day winners (PLAYBOOK_DATA.md). Only learn.TEST_TRAIT varies each week.
  Change TEST_TRAIT/TEST_EXTRA weekly; promote a test option into LOCK only after it clearly beats the rest.
- No comment questions in captions (they got zero comments).
- Judge posts by money, not views: a campaign post's value is its campaign payout.

## Files
- PLAYBOOK_DATA.md: what won and lost (scenes, physics, hooks). LEARNING.md / IDEAS.md / LAB.md: learner notes.
- learn.py (recipes, LOCK, TEST_TRAIT), daily.py (render one video), crusher.py + scenes.py (the simulation),
  brand.py (brand end cards), longform.py (1 h relax video, weekly GitHub job .github/workflows/longform.yml).
- campaign/log.md (every campaign cut), campaign/brand_submissions.md (brand posts to submit), campaign/brands.json.
- lyrics/lyric.py: lyric-video builder for the planned lyric page.

## Daily log
Every scheduled run appends ONE line to LOG.md: `- <UTC time> | <task> | <what happened / what failed>`.
Read the last 20 lines of LOG.md at the start of a run to see what other runs did.

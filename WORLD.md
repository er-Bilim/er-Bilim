# how the picture works

The profile is one picture, [`assets/moon.svg`](./assets/moon.svg), drawn by a small Python script
(standard library + fontTools, no image libraries) in [`scripts/clover`](./scripts/clover): `build.py` fetches the numbers, `moon.py` paints them.
A GitHub Action runs it every hour and commits only when the picture actually changed. Time is Bishkek time (UTC+6).

## the train

The golden train is the language chart. Every carriage is one language, as long as its share of the code
across all my repositories, private ones included (bytes of code, from the GitHub API). The five biggest get their own carriage,
the rest ride together in the small grey one at the end.

## the stations

Three lamps on the horizon carry the commits, pull requests and issues.
The observatory window counts all the hours at the keyboard, from WakaTime.
keko (a leonberger) and piki (a ragdoll) sit on the edge of the moon and watch the train go by.

## the sky

The line under the name comes from this week's commits: a clear sky when there are enough of them,
clouds drifting over the stars when the week is slow.

## four-leaf clovers

Since 13 November 2026, about one day in ten is a lucky day. Nobody knows which in advance:
the day is hashed and one hash in ten wins. On a lucky day a four-leaf clover slips out of the train
and drifts down to the moon. It grows by the footprints (one pair for every day), with the date next to it.

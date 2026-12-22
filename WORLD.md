# how the picture works

The profile is one picture, [`assets/jelly.svg`](./assets/jelly.svg), drawn by a small Python script in
[`scripts/clover`](./scripts/clover): `build.py` fetches the numbers, `jelly.py` draws, `bake.py` flattens the pencil and watercolour
into pixels with headless Chrome so that the animation on top stays light.
A GitHub Action runs it on a schedule and commits only when the picture actually changed. Time is Bishkek time (UTC+6).

## the moon jelly

A moon jelly (*Aurelia aurita*) really does carry a four-leaf shape: four horseshoes that show through its bell.
On an ordinary day they are grey-blue. On a lucky day they turn green.

Since 13 November 2026, about one day in ten is a lucky day. Nobody knows which in advance:
the date is hashed and one hash in ten wins.

## the garland

The chalk string has a pennant for every day, up to the last two months. Where a day was lucky, a clover hangs instead.
Today is at the right end.

## the deep

The dark water at the bottom is the last year of contributions, one column of pencil strokes a day, oldest on the left.
The more contributions, the higher the pencil reaches.

## the chalk lines

Languages, each line as long as its share of the code across all my repositories, private ones included
(bytes of code, from the GitHub API). Below them: commits, pull requests, hours at the keyboard from WakaTime, and the clovers found so far.

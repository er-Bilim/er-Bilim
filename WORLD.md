# how this little world works

Everything on the profile is drawn by a small Python script (standard library + fontTools, no image libraries) in [`scripts/clover`](./scripts/clover).
A GitHub Action runs it every hour and commits the pictures only when something actually changed.
Nothing is stored except a small cache of numbers: the chest, the clovers and the trophies are all worked out again from the dates and the contribution calendar each time.

Time is Bishkek time (UTC+6). Open any picture from [`assets`](./assets) on its own and hover over things — most of them have a name.

---

## the island

The island lives through the day: **morning** 06–11, **day** 11–18, **evening** 18–22, **night** 22–06. At night the windows light up and the moon shows its real phase for tonight.

**Weather** comes from this week's commits:

| commits this week | weather |
|---|---|
| 25+ | sunny |
| 8–24 | clear |
| 1–7 | cloudy |
| 0 | rain (snow in winter) |

**Seasons** follow the calendar: snow in winter, blossom in spring, gold leaves in autumn.

**The island grows** with commits. Every hundred commits is a level, and new buildings appear along the way:

| commits | unlocks |
|---|---|
| 0 | hut |
| 100 | tree |
| 300 | waterfall |
| 500 | islet |
| 800 | windmill |
| 1,200 | second hut |
| 1,600 | lighthouse |
| 2,000 | balloon |
| 2,500 | observatory |
| 3,500 | second islet |
| 5,000 | castle |

**Rare events** are rolled once per day and time of day: a shooting star (night, 1 in 4), an aurora (winter nights, 1 in 3), a cat on the island (1 in 6) and a rainbow (sunny days, 1 in 2).

**Holidays:** a fir tree with lights and presents from December 15 to January 7, a countdown to the new year all December, fireworks on new year's eve; flags for Nooruz; a pumpkin for Halloween.

Below the island a **sky whale** drifts by with a tiny meadow on its back. On **Sundays** keko and piki go whale riding.
Someone sits on the edge of the island with a laptop, legs over the side.

## now

A cork board with what I'm building, shipping and studying. In December it gets string lights.

## year in review

The year month by month as columns of blocks; the best month wears a crown.
In December and January it's the year **wrapped**, the rest of the year it's the year **so far**.
Numbers: contributions, days keko was happy (days with a commit), the best day, the longest streak, the favourite weekday and the top language.

## what it's made of

A cut through the island: every layer of rock is a language, as thick as its share of the code across all my repositories, private ones included.
Some layers hold a fossil — a snake skeleton in Python, a crystal in TypeScript, amber in JavaScript, bricks in HTML, a drop of paint in CSS, a whale in Dockerfile, a shell in Shell.
There's a small mine in the top layer, and keko buried a bone somewhere at the bottom.

## keko, piki and the daily chest

**keko** is a leonberger, **piki** is a ragdoll. They live in a cottage by the pond.

Every day there is one chest. A commit that day opens it; a day without commits, it stays shut and that day's item is gone.
What's inside is decided by the date, so nobody — me included — can change it:

| rarity | items | chance |
|---|---|---|
| common | mushroom, apple, scroll, carrot | ~62% |
| uncommon | bone, potion, clover | ~27% |
| rare | crystal, golden bone | ~10% |
| legendary | crown | ~1.5% |

On **new year's eve** the chest always holds the crown.

How they behave:

- **a commit today:** keko stands and wags, the ball bounces, piki sits by the open chest;
- **no commit yet:** keko lies and waits, piki guards the lid of the closed chest;
- **night, or three quiet days in a row:** they sleep, curled up together;
- **Sunday:** they go whale riding — there's a note on the door;
- **Wednesday:** piki is out in the meadow chasing the bee.

In winter there's a snowman. From December 15 they wear santa hats; from December 24 the chest is wrapped as a present.

## trophy shelf

Twelve trophies. Locked ones are grey silhouettes with a hint of what opens them.

| trophy | how |
|---|---|
| first crown | a crown from the chest |
| four leaves | a four-leaf clover in the meadow |
| hoarder | 100 items from the chest |
| on fire | a 7-day streak |
| unstoppable | a 100-day streak |
| 2K commits | 2,000 commits |
| castle | 5,000 commits |
| polyglot | 5 languages over 1% of the code |
| reviewer | 50 code reviews |
| PR machine | 100 pull requests |
| big day | 20 contributions in one day |
| rising star | 10 stars on my repositories |

## the clover meadow

One tile per day since November 13, 2026. Most days grow three leaves; one day in ten — decided by the date — grows four, and it goes into a pot in the garden.
Today has a flag, the days ahead are still sprouts. When the next four-leaf day is close, the wind gives a hint.
On a four-leaf day a rainbow stands over the meadow.

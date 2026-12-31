# RTP Play Legendado

**https://legendado.professorcdp.com/**

How this list was made: [read the article on Substack](https://profcaloiro.substack.com/p/a-comprehensive-self-updating-list).

A reference list of the programs on [RTP Play](https://www.rtp.pt/play/) that carry Portuguese
captions (same-language subtitles), for learners of European Portuguese who want to watch while reading along.

## What's on the page

- Every RTP Play TV program whose latest episode has Portuguese captions (what RTP
  calls *Português adaptado*), grouped by genre. Portuguese-language shows come first;
  international documentaries and foreign-language fiction, where the subtitles are a
  translation, are at the bottom.
- **English translations** of every title and description, which can be hidden to read the
  Portuguese cold first.
- A **Portugal-only license** label and filter, for titles RTP licenses for Portugal only.
- Short notes where they matter to a learner, such as *Brazilian Portuguese*.
- The same data as a spreadsheet: [rtp-play-legendado.csv](https://legendado.professorcdp.com/rtp-play-legendado.csv).

The page is one self-contained HTML file. It embeds its font and data, makes no requests to
anyone else, and has no tracking.

## How it's built

The list rebuilds itself once a week **on Jim's Mac**. The Mac's job starts every hour and does
nothing unless this week's rebuild (due from Monday 09:00) is missing, so a failed or
interrupted run is tried again within the hour. Since November 2026 RTP Play shows GitHub's data-center machines a
bot-check page, so the catalog can only be read from a home connection
([decision 0011](docs/decisions/0011-weekly-rebuild-on-jims-mac.md)). A launchd job runs
[pipeline/tools/weekly_local.sh](pipeline/tools/weekly_local.sh), which runs the pipeline in
[pipeline/](pipeline/) in its own copy of the repository, then commits and pushes the new list.
The pipeline:

1. lists every TV program in the RTP Play catalog;
2. checks each one's latest episode for a caption track;
3. sorts the titles into sections, using RTP's own tags plus a hand-kept list;
4. translates new or changed text into English (through the Anthropic API);
5. renders the page and the CSV.

The push starts the GitHub Actions workflow ([.github/workflows/site.yml](.github/workflows/site.yml)),
which renders and publishes the page to GitHub Pages and opens the weekly review issue. On
Wednesdays the workflow checks that a rebuild arrived; if none has in 8 days it opens an issue.

On the Mac: the log is `~/Library/Logs/rtp-legendado.log`; the Anthropic API key is in the
Keychain (service `rtp-legendado-anthropic`), never in a file; the launchd job is
`~/Library/LaunchAgents/com.professorcdp.rtp-legendado.weekly.plist` (a copy is in
`pipeline/tools/`). An hourly start with nothing to do (this week's rebuild is already in)
writes one "not due" line to the log and stops, without using the network. A failed run opens a "Weekly rebuild FAILED" issue, or, if GitHub
can't be reached, shows a "RTP list rebuild failed, see log" notification on the Mac.
Each run starts from a clean slate, like the old GitHub runs: only the committed data and a
24-hour page cache carry over. The script keeps the Mac awake while it runs, but closing the
lid on battery still puts it to sleep; the run then pauses and carries on when the Mac wakes
(waiting up to an hour for the network). On Monday mornings, leave the lid open, ideally plugged in.

Each run compares itself with the previous week's list, and refuses to publish if something
looks broken (the list shrinking sharply, many titles sharing one description, or the
Portugal-only labels disappearing).

- **How it works, step by step:** [pipeline/METHOD.md](pipeline/METHOD.md)
- **What has gone wrong before, and what to watch for:** [pipeline/GOTCHAS.md](pipeline/GOTCHAS.md)
- **Running it by hand:** [pipeline/README.md](pipeline/README.md)
- **Why it's set up this way:** [docs/decisions/](docs/decisions/)

## The weekly review

RTP labels every Portuguese text track the same way, whether it's captions for Portuguese audio or
subtitles translating a foreign film. So foreign-language titles can't be detected automatically.

When a weekly run adds or removes titles, it opens a GitHub issue listing them. Go through the
new titles in the Portuguese series, films, documentaries and nature sections, and add any that
aren't Portuguese-made to [pipeline/config/overrides.json](pipeline/config/overrides.json):

- `foreign_fiction`: films and series in another language;
- `international_documentary`: documentaries made abroad;
- `notes` and `page_notes`: background, and a short label shown on the page (for example,
  Brazilian Portuguese titles stay in the Portuguese sections with a *Brazilian Portuguese* label).

The next weekly run, or a manual run of the workflow from the Actions tab, moves them.

Each review issue lists every title not yet reviewed, however many rebuilds ago it appeared.
In the commit that closes it, run `python tools/mark_reviewed.py --issue N` (from `pipeline/`)
to add its titles to the baseline, `pipeline/data/reviewed.json`
([decision 0009](docs/decisions/0009-review-baseline.md)).

New titles in the Portuguese series, films and documentaries sections show an AI suggestion
(Portuguese, foreign or unsure, with a reason) from `pipeline/step05d_classify.py`, which reads
the credits on RTP's program page. It is never applied automatically. Nature & science mixes
Portuguese-made and acquired documentaries by design and isn't checked; titles confirmed
Portuguese after a doubt go in `confirmed_portuguese`
([decision 0010](docs/decisions/0010-nature-section-stays-mixed.md)).

## Caveats

- Only the latest episode of each program is checked, so a show may have captions on some
  episodes and not others.
- Titles without the Portugal-only label usually play outside Portugal, but not always, and
  rights change over time.
- For foreign-language films and series the Portuguese subtitles are a translation, not
  captions that transcribe the audio: useful for reading, not for listening.
- RTP's catalog changes constantly; treat the list as a weekly snapshot.

Data belongs to RTP – Rádio e Televisão de Portugal. The page only links to their pages and
quotes their program descriptions, with attribution. The Space Grotesk and Instrument Serif fonts are used under the SIL Open
Font License (see [pipeline/templates/fonts/](pipeline/templates/fonts/)).

# Contributing

Thanks for helping keep this list useful!

## Suggest a posting

Open an issue with the **New internship** form. No coding needed.

## Add a company job board

Most postings are found automatically. If a company uses Greenhouse, Lever or Ashby, add it to `companies.toml`:

```toml
[[boards]]
name = "Example Co"
ats = "greenhouse"      # greenhouse, lever or ashby
slug = "exampleco"
```

The slug is the part of the job board link after the domain:

| ATS | Job board link |
| --- | --- |
| Greenhouse | `https://job-boards.greenhouse.io/<slug>` |
| Lever | `https://jobs.lever.co/<slug>` |
| Ashby | `https://jobs.ashbyhq.com/<slug>` |

## Add a posting by hand

For companies the bot cannot read, add an entry to `listings.json` with `"source": "manual"` and `"board": "manual"`. The bot never changes or closes manual entries, so please set `"status": "closed"` and `"date_closed"` yourself when the posting closes.

```json
{
  "id": "manual:example-123",
  "company": "Example Co",
  "role": "Software Developer Intern",
  "location": "Toronto, ON",
  "term": "Summer 2027",
  "category": "Software Development",
  "work_mode": "Hybrid",
  "pay": "",
  "url": "https://example.com/careers/123",
  "source": "manual",
  "board": "manual",
  "date_posted": "2026-12-12",
  "date_found": "2026-12-12",
  "status": "open",
  "date_closed": null
}
```

`category` must be one of `Software Development`, `QA & Testing`, `Data & Databases`, `Cloud, DevOps & IT`, `Business Systems & Tech Analyst`, `AI & ML`.

## Run it on your computer

Python 3.11 or newer. No packages to install.

```bash
python -m unittest discover -s tests   # tests
python -m tracker.readme --check       # check listings.json
python -m tracker.update               # fetch everything and rebuild README
```

# Project plan

## Goal

A public list of Canadian tech internships that updates itself every hour.

## Decisions

| Topic | Decision |
| --- | --- |
| Range | Internships that start between Summer 2027 and Winter 2029 (ending by April 2029) |
| Roles | Matched to Ellie's resume: Software Development (incl. backend, full-stack, embedded/firmware software), QA & Testing, Data & Databases, Cloud, DevOps & IT, Business Systems & Tech Analyst, AI & ML |
| Not included | Winter 2027 starts, quant, product/project management, pure hardware (IC design, ASIC) |
| Sources | Company job boards (Greenhouse, Lever, Ashby) + SimplifyJobs data, credited in the README |
| Not used | LinkedIn, Indeed, Glassdoor (their terms do not allow scraping) |
| Update | Every hour with GitHub Actions; a commit only when something changed |
| Closed postings | 🔒 for 30 days, then moved to `archive.json` |

## How the data flows

```
companies.toml ─┐
                ├─> tracker/sources/*  (fetch)
Simplify JSON ──┘           │
                            v
                 tracker/merge.select()   Canada? intern? tech? term in range?
                            │
                            v
                 tracker/merge.merge()    add / refresh / close / archive
                            │
                            v
        listings.json + archive.json + README.md (tracker/readme.py)
```

## Safety rules

- If a company's API fails, its postings are left as they are (not closed).
- If one run would close more than half of the open postings, nothing is saved.
- Entries with `"source": "manual"` are never changed by the bot.
- When the same posting is found in two places, the company's own board wins over Simplify.

## Milestones

- [x] v0.1: manual list, README built from `listings.json`
- [x] v0.2: Greenhouse, Lever, Ashby, Simplify; merge, close, archive; hourly Action
- [ ] v0.3: Workday (RBC, TD, BMO, CIBC, SOTI, Clio, Autodesk, Trimble, ...)
- [ ] v0.4: better term and duration detection; SmartRecruiters and Workable
- [ ] Later: Discord bot or a small website

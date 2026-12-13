# JobSurf

A CLI tool for tracking **new** IT job postings across company career sites. It fetches configured sites in parallel (up to 8 concurrent workers), stores discovered postings in a local SQLite database (`data/jobs.db`), and shows only newly appeared positions on each subsequent run.

## Installation

The project is configured for Python 3.13+ in `.venv`:

```bash
.venv/bin/pip install -e ".[dev]"
```

## Usage

### Checking for new jobs

```bash
# Fetch all enabled sites, display new jobs, and mark them as seen
.venv/bin/jobsurf

# Same as above (explicit subcommand)
.venv/bin/jobsurf run

# Check only a single site by its id from config/sites.yaml
.venv/bin/jobsurf run --site 2n

# Display new jobs without marking them as seen
.venv/bin/jobsurf run --keep-new
```

Alternative invocation via Python module:

```bash
.venv/bin/python -m jobsurf
```

### Listing stored jobs

```bash
# All active jobs from the local database
.venv/bin/jobsurf list

# Filter for Java / Kotlin / JVM / Spring roles
.venv/bin/jobsurf list --java

# Only unseen (--new) or already seen (--seen) jobs
.venv/bin/jobsurf list --new
.venv/bin/jobsurf list --seen

# Filter by a specific site id
.venv/bin/jobsurf list --site jetbrains

# Include inactive jobs that are no longer listed on career sites
.venv/bin/jobsurf list --all
```

### Resetting history (fresh first run)

To clear the seen history and display all current jobs as new again, delete the local database:

```bash
rm -f data/jobs.db
```

## Console Output

- **`★`** — visual highlight for roles whose title matches key search terms in English or Czech: `java`, `kotlin`, `jvm`, `spring`, `intern`, `internship`, `junior`, `trainee`, `developer`, `programmer`, `part-time`, `praktikum`, `werkstudent`, `stáž`, `brigáda`, `zkrácený`, `částečný`, `vývojář`, `programátor`, `absolvent`. Other jobs are still shown without filtering.
- **`Links:`** — URLs are printed as clean, unwrapped lines below the table so they can be easily copied or opened in the terminal (`Cmd + click` on macOS).

## Configuring Sites

Target companies and their URLs are configured in [config/sites.yaml](config/sites.yaml).

Supported `scraper` types:

| `scraper` | Platform / Technology | Configured Companies |
|---|---|---|
| `phenom` | Phenom People (`phApp.ddo`) | PwC, MSD |
| `workday` | Workday JSON API | Valeo, Barclays |
| `almacareer` | Alma Career / `*.jobs.cz` (GraphQL) | Česká pošta, Komerční banka, NAKIT, ČSOB, Česká spořitelna, MONETA Money Bank, Raiffeisenbank, DHL IT Services |
| `typesense_jobshop` | Nuxt + Typesense | Deutsche Börse |
| `jetbrains` | JetBrains Greenhouse JSON | JetBrains |
| `greenhouse` | Greenhouse Job Board JSON API | Pure Storage |
| `smartrecruiters` | SmartRecruiters JSON API | 2N |
| `zasilkovna` | Nuxt 3 + Recruitis (`__NUXT_DATA__`) | Zásilkovna |
| `generic_html` | Static HTML (CSS selectors) | Quanti, Ataccama, Rohlik Group, EY, SEFIRA, Junior.guru, Škoda Auto |

> `jetbrains_internship` (`internship.jetbrains.com/admissions`) is currently disabled (`enabled: false`) because project listings require signing in with a JetBrains Hub account.

## Tests

```bash
.venv/bin/pytest -v
```

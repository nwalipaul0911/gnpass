# gnpass — defensive password-strength assessment

`gnpass` is a local assessment tool for generating password candidates
from profile details, so authorized auditors can evaluate password
guessability in a controlled environment. It creates a wordlist and can
compare it with a known test password; it does not attempt logins or
interact with authentication services.

**Authorized defensive use only.** Use this tool only for accounts and
systems that you own or for which you have explicit permission to
perform a password-strength assessment. Do not use its output to try to
access another person's account or system, or to bypass authentication.

**You are responsible for your use of this software.** Unauthorized
access attempts may violate criminal or civil laws, workplace or school
rules, and service terms. Consequences may include account suspension,
disciplinary action, civil liability, or prosecution. Obtain and retain
appropriate written authorization before testing. This notice is not
legal advice.

## Install

```bash
git clone https://github.com/nwalipaul0911/gnpass.git
cd gnpass
uv sync
```

No external dependencies — standard library only.

## Usage

```bash
uv run gnpass \
    --profile examples/profile.json \
    --level medium \
    -o wordlist.txt
```

Alternatively, run the module directly with `python3 -m gnpass` from the
project directory.

```
gnpass: defensive password-strength assessment only. Use only with
explicit authorization. Unauthorized access attempts may violate
law or policy and may result in disciplinary, civil, or criminal
consequences. You are responsible for your use.
gnpass: wrote 3375 candidates to wordlist.txt (level=medium, min_length=4)
```

Leave off `-o` (or pass `-o -`) to print to stdout instead, for
piping into another tool.

### Options

| Flag | Meaning |
|---|---|
| `-i/--profile` | Required JSON file containing test-subject profile data. |
| `--level` | `basic`, `medium` (default), or `full`. Each is a superset of the one before and grows the output. |
| `--min-length` | Drop candidates shorter than this (default 4). |
| `--max` | Cap the output, shortest candidates first (default 50000). `none` disables the cap. |
| `-o/--output` | Output file, or `-` for stdout. |
| `--quiet` | Suppress the banner/summary on stderr (stdout output is unaffected either way). |

### JSON profiles

Test-subject information is supplied through JSON. The example profile is in
[`examples/profile.json`](examples/profile.json).

Supported sections include identity, family, work, education, location,
pets, interests, online information, dates, and custom fields. Arbitrary
nested fields are also flattened into candidate terms.

The primary recognized fields include:

- `identity.full_name`, `identity.birth_name`, `identity.nickname`, `identity.birthday`
- `family.partner`, `family.parents`, `family.siblings`, `family.children`, `family.grandparents`
- `work.company`, `work.job_title`, `work.department`, `work.office`
- `education.school`, `education.degree`, `education.graduation_year`
- `location.city`, `location.country`, `location.place_of_birth`
- `pets[].name`
- `interests.hobbies`, favorite fields, and other interest lists
- `online.handles`, `online.usernames`, and platform names
- `dates.other_important_dates`
- `custom.extra_words` and arbitrary custom fields

The profile file may contain sensitive personal data. Store it locally with
restrictive permissions and do not log or share it.

### Levels, roughly

- **basic** — name parts and date tokens, normal capitalization, a short suffix list (`1`, `123`, `!`, current-ish years, ...).
- **medium** — adds leetspeak (`a`→`4`, `e`→`3`, `i`→`1`, `o`→`0`, `s`→`5`, `t`→`7`) and name+date combinations (`John1998`, `1998John`).
- **full** — adds two-word combinations (`JohnRex`, `MarkRex`) and a longer suffix list. Grows fast — use `--max` to keep it bounded.

Output is deduplicated and sorted shortest-first. Use it only to assess
password strength in an authorized, controlled test; do not use it as
input to login attempts against live accounts or services.

## Benchmarking

`benchmark.py` performs a local comparison: it checks whether a known,
synthetic or explicitly authorized test password appears in a generated
wordlist and reports its position. It does not submit passwords to any
account or service.

```bash
python3 benchmark.py wordlist.txt "Rex21071998"
```

```
Wordlist: wordlist.txt
Scanned in 0.001s
Hit rate: 1/1 password(s) found

  HIT   'Rex21071998'  at line 6298 of 7102 (88.68% of the way through)
```

Use only test passwords you are authorized to handle. Avoid putting
real user passwords or sensitive profile data in shell history, logs,
shared files, or third-party services.

## Running the tests

```bash
uv run pytest
```

## Ideas for defensive assessment extensions

- Add a `--policy` flag that filters candidates against a password
  policy (e.g. "must contain upper, lower, digit, symbol") to measure
  how policy requirements change guessability.
- Add a second leetspeak mapping and generate both, to see how much a
  second substitution style changes hit rate vs. wordlist size.
- Compare results against an approved, locally stored reference dataset
  using synthetic or explicitly authorized test accounts; protect the
  dataset and results as sensitive security information.
- Chart rank vs. `--level` and `--max` to show the guessability/
  wordlist-size tradeoff.

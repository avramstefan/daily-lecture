# The Daily Lecture

A small old-style newspaper, made from your chosen news sites and newsletters and
emailed to you as a PDF every morning. It runs on GitHub, so your PC can stay off.

    1. Subject
    Source - Category - Labels
    Description
    Why does it matter?

## Set up (once)

1. Create a public GitHub repository and push this folder to it.
2. With a Claude Pro or Max plan, run `claude setup-token` on your computer and copy the token.
   It lasts one year. The paper uses your plan's usage limits, so there is nothing extra to pay.
3. In your Google account turn on 2-Step Verification, then create an app password
   at https://myaccount.google.com/apppasswords
4. In the repository: Settings > Secrets and variables > Actions > New repository secret

   | Name | Value |
   |---|---|
   | `CLAUDE_CODE_OAUTH_TOKEN` | the token from `claude setup-token` |
   | `GMAIL_ADDRESS` | the Gmail address that sends the paper |
   | `GMAIL_APP_PASSWORD` | the app password |
   | `MAIL_TO` | optional, if the paper should go to another address |

5. Actions > Check sources > Run workflow. Fix or remove any source marked FAIL.
6. Actions > Daily paper > Run workflow. The paper should arrive in a few minutes.

It then runs daily at 08:05 Bucharest time (GitHub may start it late). Change the time in
`.github/workflows/daily.yml`.

## Add or remove a source

Open `sources.toml` on github.com (works on a phone), press the pencil, add or delete a
line, and commit. "Check sources" then runs by itself and shows whether each one works.
Topics, story counts, what you want from each topic, story length, language and the paper's name
are in `settings.toml`. The two idioms at the end are drawn from `data/idiom_pool.json`
(Wiktionary, CC BY-SA 4.0; rebuild with `python build_idioms.py`), with `idioms.toml` as backup.

## Labels

- **Kind**: News, Analysis, Opinion, Essay or Research, judged by AI from the text.
- **Outlet**: the publication's political rating from `sources.toml`. The ones included
  come from AllSides, which rates from a US point of view. Others show "Unrated".
- **Piece**: how far left or right the argument in a political opinion or analysis is,
  judged by AI from the text alone. It describes the piece, not the writer, and can be wrong.

## Limits

- It reads only what publishers put in their feeds. It does not get around paywalls.
- Some sites, Substack included, may refuse requests from GitHub's servers. They are
  listed at the bottom of the paper.
- For personal reading: the paper is emailed to you and not published in this repository.
  What is saved: links of used stories (`data/seen.json`), the last week's headlines so
  events are not repeated (`data/headlines.json`) and the idioms already shown.

## Run it on your own computer

    python -m venv .venv
    .venv\Scripts\activate          # Windows; elsewhere: source .venv/bin/activate
    pip install -r requirements.txt
    python lecture.py --no-ai --open

Needs Python 3.11+ and Chrome or Edge. The full paper also needs
[Claude Code](https://code.claude.com/docs/en/setup), signed in; then run `python lecture.py --open`.
For email, copy `.env.example` to `.env` and fill it in. Tests: `pip install pytest`, then `pytest`.

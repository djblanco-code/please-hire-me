# Start here

This folder is a job-application helper. Claude, the AI assistant, finds real job postings that match
you, fills in each company's own application form in your Chrome browser with your real information,
and submits it. It keeps a list of everything it sent, with a screenshot of each one.

You set it up once by answering Claude's questions. After that you open it and type one word.

**What it will never do:** make up anything about you, create accounts or type passwords, solve
"I'm not a robot" puzzles, or apply anywhere you did not agree to. When something stops it, the job
goes on your "Apply yourself" list instead.

---

## What you need

- A Windows 10/11 PC or a Mac (macOS 13 or newer).
- **A paid Claude plan (Pro or higher).** The free plan cannot run this.
- **Google Chrome.**
- **Your resume as a PDF.**
- About 45 minutes for setup, most of it Claude's first job search running while you wait.

## Setup: 6 steps

### 1. Install the Claude app and sign in
Download it, install it, and sign in with your Claude account:
- Windows: https://claude.ai/claude-code/desktop-download?platform=win
- Mac: https://claude.ai/claude-code/desktop-download?platform=mac
- If a link does not open, search for "Claude desktop app download" and use the official claude.ai or claude.com page.

### 2. Install Python (and Git on Windows)
- **Python:** https://www.python.org/downloads/ → the big yellow Download button.
  - **Windows:** on the first installer screen, tick **"Add python.exe to PATH"** before clicking Install.
- **Windows only, also Git:** https://git-scm.com/downloads/win → "Click here to download". Accept
  every default.
- **Mac only:** open the Terminal app, type `git --version`, press Enter. If a box offers to install
  "command line developer tools", click Install.

### 3. Add Claude to Chrome
1. Install the extension: https://chromewebstore.google.com/detail/claude/fcoeoabgfenejglbffodgkkbkcdhcgfn
2. Click the Claude icon in Chrome's toolbar and sign in with **the same account** as the app.
   (A different account looks exactly like "not installed".)
3. Leave Chrome open whenever Claude is applying.

### 4. Get this folder onto your computer
On the GitHub page you were sent, click the green **Code** button → **Download ZIP**. Open the
download and drag the folder inside (it is called `please-hire-me-main`; the name does not matter) to
your **home folder**, not Documents or Desktop (those are often
synced to OneDrive or iCloud, which would upload your applications, and a Mac blocks scheduled runs there):
- **Windows:** open File Explorer, click the address bar, type `%USERPROFILE%` and press Enter. Drop it there.
- **Mac:** in Finder, choose Go → Home. Drop it there.

### 5. Open the folder in Claude and say "set me up"
1. In the Claude app, open the **Code** tab.
2. Choose the folder you just moved (your home folder → the folder).
3. Type: **set me up** and press Enter.

Claude checks your computer, then fixes or tells you what is missing. It asks for your resume and reads it, and shows
you what it pulled out so you can correct it. It also asks you one list of questions (around 30, most of
them one-word answers). **Answer them all in one message.** The answers are what let it apply without getting stuck later. It asks things like:
- the jobs you want. It also suggests similar job titles you may not have thought of; cross out any you don't want.
- where you would work, and the lowest pay you would take
- a few things forms ask surprisingly often: how to say your name, why you are looking, your time zone
- four yes/no choices: diversity questions, arbitration agreements, short "why this company" answers, and consent questions

Then it runs its first job search (10-25 minutes) and shows you 10 jobs it found: **"Are these the kinds
of jobs you want?"** Say what is off and it adjusts. Finally it fills out your first real application
and **stops before submitting it** so you can check it. You say "submit" or "don't".

You will see "Allow?" prompts while Claude works. They are Claude asking before it runs something on
your computer. For this folder's own scripts and for Chrome, choosing the "always allow" option saves
you clicking the same thing over and over.

### 6. That's it

## Every day after that

Open the Claude app → Code tab → this folder, and type **/round**. Claude applies to up to 10 fresh jobs,
newest first, then tells you what it sent and what it could not. Run it again for 10 more. Short rounds
are much faster than one long one.

- **What did it send?** Open `logs/job-tracker.md` in the folder: everything it applied to, and your
  "Apply yourself" list. Or on Windows double-click `tracker.cmd` for a dashboard in your browser.
- **It asked me a question at the end.** When a form asks something it has no answer for (say, "Are
  you willing to travel 50%?"), it skips that job and saves the question. Reply
  **answer question 1: your answer**. It saves your answer, puts the skipped jobs back in line, and
  never gets stuck on that question again. Your open questions are in `logs/questions-for-you.md`.
- **Your monitor can be off**, but the computer must stay awake and signed in, with Chrome open.

## Optional extras (each one gets more applications through)

Ask Claude about any of these by name. It walks you through them. None is needed to start.

- **Big-company job sites (Workday, Google, Amazon):** these only take applications through an
  account. Make the account yourself, stay signed in in Chrome, and tell Claude the site.
- **Email codes:** some forms email a code after you submit. A Gmail "app password" lets Claude
  finish those without ever seeing the code. You type the password yourself, never into the chat.
- **Run on a schedule** (for example every 3 hours) instead of typing /round. This needs Claude's
  command-line tool as well as the app, and runs without "Allow?" prompts; Claude explains both first.
- **A free JobDataLake account** (https://www.jobdatalake.com/register) finds many more jobs, and outside
  software engineering it is where most of them come from. You paste its key into the settings file
  yourself; the free 100 credits a month are already budgeted in the settings.

## Your information stays on your computer

Your answers, resume, application records and screenshots are saved only in this folder, and are
never uploaded anywhere except the job applications you send. The only things that leave your
computer are those applications, Claude doing its work, job-board searches, and Gmail if you set it up.
**If you ever share this folder, share the GitHub link, not your copy.** Your copy contains your personal files.

## If something goes wrong

| What you see | What to do |
|---|---|
| "Python was not found" | Tell Claude "fix python". On Windows it runs `scripts/fix_windows_python.sh`. If Python is not installed, do step 2. |
| Claude says Chrome is not connected | Open Chrome. Click the Claude icon and check you are signed in with the same account. Wait a minute and try again. |
| It keeps asking the same thing | Answer it with "answer question N: ...". That is how it learns. |
| A job site wants you to log in | That job is on your "Apply yourself" list. Apply there yourself, or see "Big-company job sites" above. |
| Anything else | Ask Claude in plain words, in this folder. It has a full map of how everything works (`docs/ARCHITECTURE.md`). |

## Why isn't this a Docker container?

Docker would make setup harder, not easier, and it would break the main thing this does. Claude has to
type into **your own Chrome**, through the extension, signed in as you. A container is a sealed-off
computer with no access to that. Company forms also check that a real browser is being used, and a
container browser gets flagged as a bot. So the setup is just this folder plus the Claude app, and
Claude does the technical parts for you.

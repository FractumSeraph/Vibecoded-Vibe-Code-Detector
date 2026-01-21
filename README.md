This tool is vibe coded. everything below this sentence is courtesy of Gemini, as are all other files in this repo... Enjoy!


# 🕵️ AI Detective

A zero-setup Python tool to scan GitHub repositories for signs of AI generation.

### Why this exists
I noticed a massive increase in "new tools" being posted to communities like Reddit, Hacker News, and Twitter. Upon inspection, many of these are clearly generated entirely by LLMs (ChatGPT, Gemini, Claude) with little to no human oversight.

I built this script to automate the "sniff test." It looks for the common fingerprints that AI coding agents leave behind—from specific configuration files to the "tutorial voice" they use in comments.

### Features
* **Zero Dependencies:** Runs on standard Python (`urllib`, `json`, `re`). No `pip install` or API tokens required.
* **Smart File Selection:** Doesn't just scan the root. It intelligently hunts for:
    * The **largest source file** (to check for "code dumps").
    * **Test files** (which AIs love to write with excessive comments).
    * The **README** (for conversational filler).
* **Heuristic Detection:**
    * **The "Tutorial Voice":** Detects the "We will now..." phrasing common in LLM explanations but rare in solo dev comments.
    * **Gemini Fingerprints:** Checks for specific idioms ("smoking gun", "gold standard") and numbered comment lists (`# 1. Step one`).
    * **Suspicious Artifacts:** Flags config files like `.cursorrules`, `.windsurfrules`, or `copilot-instructions.md`.
    * **Commit Patterns:** Flags suspiciously large initial commits (generating a whole app in one go) and bot authors.

### Usage
1.  **Download** the `detect.py` file.
2.  **Run** it with a GitHub URL:

```bash
python detect.py https://github.com/username/repository
```

### Sample Output

```text
🕵️  Investigating username/repository...
   Fetching file tree...
   Scanning files: ['README.md', 'src/main.py', 'tests/test_auth.py']

--- 📄 CASE FILE REPORT ---
AI Probability: 85%
🚨 VERDICT: HIGH LIKELIHOOD of AI.

Evidence:
- Found AI tool config: .cursorrules
- In src/main.py: Tutorial-style 'We' in comments: '# We explicitly handle the error here...'
- In src/main.py: Found numbered list in comments (Gemini pattern): '# 1. Initialize the database'
- Suspiciously large initial commit: +1200 lines (Code Dump?)
```

### How it Works
The script uses the GitHub public API (anonymous access) to fetch the file tree and commit history. It then downloads specific file "blobs" to perform text analysis using Regex.

* **Score < 20%:** Likely organic/human code.
* **Score > 50%:** Strong indicators of AI generation.

### Limitations
* **Rate Limits:** Without an API token, GitHub limits you to 60 requests/hour. If you scan too many repos too quickly, the script will pause and warn you.
* **False Positives:** A fast typist who writes very detailed, tutorial-style comments might trigger a false positive.
* **"Cyborg" Code:** Experienced developers who use AI as a tool (not a crutch) will likely clean up these artifacts, making them harder to detect.

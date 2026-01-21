import sys
import json
import urllib.request
import urllib.error
import re
import base64

# --- CONFIGURATION ---

GEMINI_PHRASES = [
    "smoking gun", "gold standard", "game changer", "best practice",
    "here is the code", "hope this helps", "happy coding", 
    "feel free to", "let me know", "certainly!", "in this example",
    "key features", "**note:**", "**important:**", "users_list",
    "comprehensive guide", "step-by-step", "summary of changes"
]

AI_EMOJIS = ["✨", "🚀", "💡", "🤖", "⚠️", "🔥", "✅", "📦", "📝", "🎉", "💎"]

AI_CONFIG_FILES = [
    ".cursorrules", ".windsurfrules", "copilot-instructions.md", 
    ".aidev", "prompts.md", ".gemini", "GEMINI.md", ".cursorignore"
]

ALLOWED_EXTENSIONS = ('.py', '.js', '.ts', '.go', '.rs', '.java', '.cpp', '.c', '.h', '.html', '.css', '.md', '.txt')
IGNORED_FILES = ('package-lock.json', 'yarn.lock', 'cargo.lock', '.min.js', '.map')

# --- UTILITIES ---

def get_api_data(url):
    req = urllib.request.Request(url)
    req.add_header('User-Agent', 'Python-AI-Detector') 
    try:
        with urllib.request.urlopen(req) as response:
            return json.loads(response.read().decode())
    except urllib.error.HTTPError as e:
        if e.code == 403:
            print("\n❌ Error: GitHub API Rate Limit Exceeded (60 reqs/hour).")
            sys.exit(1)
        return None
    except Exception:
        return None

def analyze_text(text, filename):
    reasons = []
    text_lower = text.lower()
    
    # 1. Check Specific Phrases
    for phrase in GEMINI_PHRASES:
        if phrase in text_lower:
            reasons.append(f"Found Gemini phrase: '{phrase}'")

    # 2. Check for "We" statements in comments
    # Regex: comment char -> text -> word boundary "we" -> word boundary
    comment_pattern = re.compile(r"^\s*(\#|\/\/|\*).*\bwe\b.*", re.MULTILINE | re.IGNORECASE)
    we_matches = comment_pattern.findall(text)
    if we_matches:
        reasons.append(f"Tutorial-style 'We' in comments: '{we_matches[0].strip()[:40]}...'")

    # 3. Check for Numbered Lists in Comments (Gemini Habit)
    # Matches: Space -> Comment Char -> Space -> Digit -> Dot -> Space
    # Example: "# 1. Initialize variables"
    list_pattern = re.compile(r"^\s*(\#|\/\/|\*)\s*\d+\.\s", re.MULTILINE)
    list_matches = list_pattern.findall(text)
    if list_matches:
        reasons.append(f"Found numbered list in comments (Gemini pattern): '{list_matches[0].strip()}'")

    # 4. Check for Emojis
    found_emojis = list(set([char for char in text if char in AI_EMOJIS]))
    if found_emojis:
        reasons.append(f"Suspicious emoji usage: {' '.join(found_emojis)}")

    return reasons

def select_files_to_scan(tree_data):
    targets = []
    all_files = [
        f for f in tree_data 
        if f['type'] == 'blob' 
        and f['path'].endswith(ALLOWED_EXTENSIONS)
        and not any(ign in f['path'] for ign in IGNORED_FILES)
    ]

    readme = next((f for f in all_files if f['path'].lower() == 'readme.md'), None)
    if readme: targets.append(readme)

    # Sort by size to find the "Blob"
    sorted_by_size = sorted(all_files, key=lambda x: x.get('size', 0), reverse=True)
    if sorted_by_size and sorted_by_size[0] != readme:
        targets.append(sorted_by_size[0])

    test_file = next((f for f in all_files if 'test' in f['path'].lower() and f not in targets), None)
    if test_file: targets.append(test_file)
    
    # Backfill
    for f in sorted_by_size:
        if len(targets) >= 3: break
        if f not in targets: targets.append(f)
            
    return targets

# --- MAIN LOGIC ---

def analyze_repo(repo_url):
    match = re.search(r"github\.com/([^/]+)/([^/]+)", repo_url)
    if not match:
        print("❌ Invalid GitHub URL.")
        return
    
    owner, repo_name = match.groups()
    api_base = f"https://api.github.com/repos/{owner}/{repo_name}"
    
    print(f"🕵️  Investigating {owner}/{repo_name}...")

    score = 0
    evidence = []

    # 1. CHECK HISTORY (Huge Initial Commit)
    # Get up to 100 commits to try and find the first one
    commits = get_api_data(f"{api_base}/commits?per_page=100")
    if commits:
        # The last item in the list is the oldest one returned
        initial_commit = commits[-1] 
        # Get detailed stats for this commit
        full_commit = get_api_data(f"{api_base}/commits/{initial_commit['sha']}")
        
        if full_commit:
            stats = full_commit.get('stats', {})
            additions = stats.get('additions', 0)
            msg = full_commit['commit']['message'].lower()
            
            # Heuristic: If initial commit is massive (>500 lines)
            if additions > 500:
                score += 20
                evidence.append(f"Suspiciously large initial commit: +{additions} lines (Code Dump?)")
            
            # Check commit author for bots
            author_name = full_commit['commit']['author']['name']
            if "bot" in author_name.lower() or "copilot" in author_name.lower():
                score += 15
                evidence.append(f"Bot commit author: {author_name}")

    # 2. FILE TREE SCAN
    repo_info = get_api_data(api_base)
    if not repo_info: return
    default_branch = repo_info.get("default_branch", "main")

    print("   Fetching file tree...")
    tree_data = get_api_data(f"{api_base}/git/trees/{default_branch}?recursive=1")
    
    if tree_data and 'tree' in tree_data:
        all_files = tree_data['tree']
        
        # Check Configs
        for f in all_files:
            fname = f['path'].split('/')[-1]
            if fname in AI_CONFIG_FILES:
                score += 30
                evidence.append(f"Found AI tool config: {fname}")
        
        # Smart Select & Scan
        targets = select_files_to_scan(all_files)
        print(f"   Scanning files: {[f['path'] for f in targets]}")
        
        for file_obj in targets:
            blob_data = get_api_data(file_obj['url'])
            if blob_data and 'content' in blob_data:
                try:
                    raw_content = base64.b64decode(blob_data['content']).decode('utf-8')
                    file_evidence = analyze_text(raw_content, file_obj['path'])
                    if file_evidence:
                        score += (10 * len(file_evidence))
                        for reason in file_evidence:
                            evidence.append(f"In {file_obj['path']}: {reason}")
                except: pass

    # --- REPORT ---
    score = min(score, 100)
    print("\n--- 📄 CASE FILE REPORT ---")
    print(f"AI Probability: {score}%")
    
    if score > 50:
        print("🚨 VERDICT: HIGH LIKELIHOOD of AI.")
    elif score > 20:
        print("⚠️ VERDICT: SUSPICIOUS activity.")
    else:
        print("✅ VERDICT: Likely Organic/Human.")
        
    print("\nEvidence:")
    if not evidence:
        print("No obvious indicators found.")
    for line in evidence:
        print(f"- {line}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python detect.py <github_repo_url>")
    else:
        analyze_repo(sys.argv[1])

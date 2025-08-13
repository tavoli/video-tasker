# Setting up `vt` as a Global Command

## Quick Setup

Add `vt` to your PATH so you can use it from any project directory:

```bash
# Add to your shell configuration (~/.zshrc or ~/.bashrc)
echo 'export PATH="$PATH:$HOME/StormX/video-tasker"' >> ~/.zshrc

# Reload your shell configuration
source ~/.zshrc

# Make vt executable (if not already)
chmod +x ~/StormX/video-tasker/vt
```

## Usage Examples

### Creating GitHub Issues from Any Project

1. **Navigate to your project directory**:
```bash
cd ~/projects/my-app
```

2. **Create issue from a video recording**:
```bash
# Records a bug, extracts transcript, analyzes code, creates issue
vt create-issue ~/Desktop/bug-recording.mkv

# With custom labels
vt create-issue ~/Desktop/feature.mov --labels enhancement,priority-high

# Dry run to preview without creating
vt create-issue ~/Desktop/issue.mkv --dry-run

# Quick mode for faster analysis (skips file searching)
vt create-issue ~/Desktop/bug.mkv --quick

# Increase timeout for large projects
vt create-issue ~/Desktop/complex.mkv --timeout 300

# Debug mode to see Claude's raw response
vt create-issue ~/Desktop/bug.mkv --debug
```

3. **Create issue from existing transcript**:
```bash
# Use a previously extracted transcript
vt create-issue ~/video-tasker/output/transcripts/bug.txt

# Specify repo explicitly (if not auto-detected)
vt create-issue transcript.txt --repo myorg/myrepo

# Different repos for code and issues (common in monorepos)
vt create-issue bug.mkv --issue-repo myorg/issues --code-repo myorg/frontend

# Or just specify issue repo (uses current dir for code context)
vt create-issue feature.txt --issue-repo company/project-issues
```

4. **Handling Different Repository Scenarios**:
```bash
# Scenario 1: Issues in a different repo than code
cd ~/projects/frontend-app
vt create-issue bug.mkv --issue-repo company/issues-tracker

# Scenario 2: Monorepo with central issue tracking
cd ~/monorepo/packages/auth
vt create-issue auth-bug.mkv --issue-repo company/monorepo-issues

# Scenario 3: Override auto-detected repo
vt create-issue feature.mkv --repo company/product-backlog

# Scenario 4: Specify both repos explicitly
vt create-issue bug.mkv \
  --code-repo company/app \
  --issue-repo company/app-issues
```

### How It Works

When you run `vt create-issue` from any directory:

1. **Context Detection**: Uses your current directory as the project context
2. **Repository Auto-detection**: Reads git remote to find GitHub repo
3. **Video Processing**: If input is video, extracts transcript first
4. **Claude Analysis**: 
   - Analyzes the transcript
   - Searches your project for related files
   - Generates detailed issue content
5. **Issue Creation**: Uses `gh` CLI to create the issue

### Environment Setup

Make sure you have:

1. **Google Cloud Auth** (for video extraction):
```bash
gcloud auth application-default login
```

2. **GitHub CLI Auth** (for issue creation):
```bash
gh auth login
```

3. **Claude CLI** installed and configured

4. **Environment Variables** (in `~/.zshrc` or `.env`):
```bash
export VIDEO_TASKER_BUCKET=your-bucket-name
```

### Video Processing Commands

The original video processing commands still work:

```bash
# From any directory
vt extract ~/videos/demo.mkv
vt convert ~/videos/raw.mov
vt batch-extract
vt list
```

### Troubleshooting

1. **"command not found: vt"**
   - Make sure PATH is updated: `echo $PATH | grep video-tasker`
   - Reload shell: `source ~/.zshrc`

2. **"Permission denied"**
   - Make executable: `chmod +x ~/StormX/video-tasker/vt`

3. **"No repo detected"**
   - Ensure you're in a git repository
   - Or specify explicitly: `--repo owner/name`

4. **"Claude not found"**
   - Install Claude CLI: https://claude.ai/cli

5. **"gh: command not found"**
   - Install GitHub CLI: `brew install gh` (macOS)
   - Authenticate: `gh auth login`
# Helper Scripts

Shell scripts that extend Claude Code's capabilities.

## Overview

These scripts live in `~/.claude/bin/` and are called from skills or directly.

## Scripts in This Repository

### quality-score

Mechanical quality checker for deliverables. No LLM involved — pure regex. Starts at 100, deducts for common issues (unresolved `[brackets]`, TODO/FIXME, missing first-line summary, wrong naming, stale generated files).

**No setup required.** Copy and make executable:

```bash
cp bin/quality-score ~/bin/
chmod +x ~/bin/quality-score
```

**Usage:**
```bash
quality-score README.md                      # Score a file
quality-score ~/projects/my-project/         # Score a directory
quality-score report.md --verbose            # Show all details
quality-score report.md --json               # JSON output
quality-score report.md --rubric data        # Force data rubric
```

**Customisation:** Edit the `BRAND_RUBRICS` dict at the top of the script to add client-specific colour and font checks. Each brand rubric auto-detects by matching strings in the file path.

### sendemail-template

A template for sending emails via Gmail SMTP.

**Setup required:** See `skills/needs-credentials/sendemail/SETUP.md`

**Usage:**
```bash
~/.claude/bin/sendemail -s "Subject" -b "Message body"
```

## Creating Your Own Scripts

### Location

Put scripts in `~/.claude/bin/`:
```bash
mkdir -p ~/.claude/bin
```

### Make Executable

```bash
chmod +x ~/.claude/bin/your-script
```

### Permissions

Do not pre-approve the whole folder (`Bash(~/.claude/bin/*)`): any script placed there, including
one the agent has just written, would then run with no prompt. Approve one named script at a time,
and only if it is harmless with any arguments.

Leave `sendemail` to prompt each time: it can mail any file to any address, so a hidden
instruction in a page or document could use it to send your data out. The prompt lets you check
the recipient and the attachment.

### Best Practices

1. **Use full paths in scripts** — Don't rely on PATH
2. **Read credentials from files** — Not hardcoded
3. **Add usage help** — `--help` flag
4. **Handle errors gracefully** — Exit codes and messages

### Template Script

```bash
#!/bin/bash
# Description: What this script does
# Usage: script-name [options]

set -e  # Exit on error

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -h|--help)
            echo "Usage: script-name [options]"
            echo "Options:"
            echo "  -h, --help    Show this help"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Your script logic here
echo "Done!"
```

## Integration with Skills

Skills can call scripts:

```markdown
## Usage

\`\`\`bash
~/.claude/bin/your-script --option value
\`\`\`
```

Claude will run the script when the skill is invoked.

## Syncing Scripts

If you use Dropbox/iCloud for multi-machine sync:

```bash
# Store scripts in synced location
mkdir -p ~/Dropbox/.claude-sync/bin

# Symlink to standard location
ln -s ~/Dropbox/.claude-sync/bin ~/.claude/bin
```

Both machines can then use the same scripts.

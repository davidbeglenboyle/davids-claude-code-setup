# Claude Code Permissions Guide

How to configure what Claude Code can do without asking.

## Overview

Claude Code asks permission before:
- Running bash commands
- Accessing websites
- Reading/writing files outside the project
- Using skills

You can pre-approve actions by adding them to `~/.claude/settings.json`.

## Basic Structure

```json
{
  "permissions": {
    "allow": [
      "// Category comment",
      "Pattern(scope)",
      "Pattern(scope)"
    ]
  }
}
```

**Comments:** Lines starting with `//` are ignored. Use them to organize.

## Permission Patterns

### Bash Commands

```json
"Bash(git status)"           // One exact command
"Bash(npm run test)"         // One exact command you trust
"Bash(ls:*)"                 // A harmless read-only tool, any arguments
"Bash(~/bin/my-report)"      // One named script you wrote and reviewed
```

**The `:*` wildcard** matches any arguments, so use it only for commands that are harmless with
ANY arguments (`ls`, `pwd`, `wc`). Never use it on an interpreter, package manager, network client,
git, or a whole scripts folder. These look convenient and are NOT safe; do not add them:

```json
"Bash(git:*)"        // NO: git can run any code (hooks, aliases, -c options) and overwrite files
"Bash(npm:*)"        // NO: npm runs package install scripts
"Bash(python3:*)"    // NO: runs any code
"Bash(~/bin/*)"      // NO: any script in that folder, including one the agent just wrote
```

### Web Access

```json
"WebFetch(domain:github.com)"           // Single domain
"WebFetch(domain:docs.python.org)"      // Documentation sites
"WebFetch(domain:api.openai.com)"       // API endpoints
```

**Note:** Subdomains require separate entries. `github.com` doesn't include `api.github.com`.

### File Writes

File-writing rules are written as `Edit(...)`; they cover the Write tool too.

```json
"Edit(./scratch/**)"     // A scratch folder inside the current project
```

Do not pre-approve writes to these (as `Edit(...)` or `Write(...)`); let each one prompt:

```json
"Write(~/.claude/*)"     // NO: Claude's own settings, hooks and skills; a write here can switch off every safeguard
"Write(/tmp/*)"          // NO: shared with every other program on the machine
"Write(~/*)"             // NO: your whole home folder, including shell start-up files
```

### Skills

```json
"Skill(skill-name)"      // Specific skill
"Skill(*)"               // All skills (not recommended)
```

### MCP Tools

```json
"mcp__server__tool"      // Specific MCP tool
```

## Recommended Starting Set

```json
{
  "permissions": {
    "allow": [
      "// Git (read-only forms)",
      "Bash(git status)",
      "Bash(git diff)",
      "Bash(git log --oneline)",

      "// File operations (trash, not rm — see SAFETY-TRASH-OVER-RM.md)",
      "Bash(ls:*)",
      "Bash(mkdir:*)",

      "// Common domains",
      "WebFetch(domain:github.com)",
      "WebFetch(domain:stackoverflow.com)"
    ],
    "deny": [
      "Bash(rm:*)"
    ]
  }
}
```

### Keep the allow-list narrow

Do not pre-approve interpreters, package managers or network clients (`python3`, `node`, `npm`, `npx`, `pip`, `brew`, `curl`, `wget`, `sqlite3`), and do not use `Bash(git:*)` or `Write(~/.claude/*)`. Each of those can run any code, send files to any host or rewrite your own settings, so a hidden instruction in a web page, email or document could use them with no prompt. A `rm` deny rule does not help, because Python or `git clean` can delete just as well. Let Claude prompt for these, or approve one exact command (for example `Bash(npm run test)`). Prompting more often is the price of staying in control.

## Settings Files

### settings.json (Global)

Location: `~/.claude/settings.json`

Contains:
- Permission allow-list
- Environment variables
- Hooks
- Plugin configuration

**Syncs between machines:** If you use cloud sync, this file can be shared.

### settings.local.json (Machine-specific)

Location: `~/.claude/settings.local.json`

Contains:
- Machine-specific overrides
- Local paths
- Accumulated permissions from prompts

**Does NOT sync:** Keep this machine-specific.

## Adding Permissions Incrementally

When Claude asks permission:
1. Approve the action once
2. Choose "Always allow" ONLY for a command that is harmless with any arguments (`ls`, `pwd`,
   `wc`) or one exact command you trust. Never for an interpreter (`python3`, `node`), a package
   manager (`npm`, `pip`, `brew`), a network client (`curl`, `wget`), git beyond the exact
   read-only forms above, or writes to `~/.claude/`: approve those one call at a time
3. The permission is added to `settings.local.json`. Open it and check the rule that was actually
   stored: "Always allow" can save a wider pattern than the one command you saw

Periodically review `settings.local.json`. Move a rule to the global `settings.json` only if it
passes the "Keep the allow-list narrow" test above; delete any broad rule you find.

## Cleaning Up Permissions

Over time, `settings.local.json` accumulates cruft:
- One-time commands
- Debug fragments
- Project-specific paths

**Quarterly cleanup:**
1. Open `settings.local.json` and `settings.json`
2. Remove project-specific entries and one-time commands
3. Remove every broad rule: a `:*` wildcard on an interpreter, package manager, network client or
   git, a whole-folder script rule, and any write rule for `~/.claude/`, `/tmp/` or `~/`
4. Move a frequently used rule to `settings.json` only if it passes "Keep the allow-list narrow"

## Environment Variables

Add environment variables for skills:

```json
{
  "env": {
    "ANTHROPIC_API_KEY": "sk-...",
    "TELEGRAM_BOT_TOKEN": "${TELEGRAM_BOT_TOKEN}"
  }
}
```

**Better approach:** Set in shell profile (`~/.zshrc`) instead:
```bash
export ANTHROPIC_API_KEY=$(cat ~/.config/secrets/anthropic-api-key)
```

This keeps credentials out of settings files.

## Safety: Block `rm`, Use `trash`

By default, many setups include `Bash(rm:*)` in the allow list. This lets Claude permanently delete files without asking. Consider replacing it with `Bash(trash:*)` and adding `Bash(rm:*)` to the deny list instead.

See **[SAFETY-TRASH-OVER-RM.md](SAFETY-TRASH-OVER-RM.md)** for the full rationale and setup.

## Tips

### Start Restrictive, Loosen as Needed
Don't add `Bash(*)`. Start with specific commands and expand.

### Organize with Comments
Use `//` comments to group related permissions. Future-you will thank you.

### Separate Global vs Local
- `settings.json`: Patterns you want everywhere
- `settings.local.json`: Machine-specific, accumulated

### Check Syntax
Invalid JSON breaks permissions. Use `jq . ~/.claude/settings.json` to validate.

### Backup Before Major Changes
```bash
cp ~/.claude/settings.json ~/.claude/settings.json.backup
```

# Hindi Horror Reel Studio

Turn an Indian folk-horror idea into a Hindi story, a vertical animated reel and a posting kit. Pick a topic by number, or bring your own story. Resume after a session ends without losing your selection or submitting the same paid job again.

**[Start in Codex](#codex) · [Claude Code](#claude-code) · [Gemini](#gemini) · [Other assistants](#other-assistants) · [Resume or reuse a report](#resume-or-reuse-a-report)**

> Try it without spending credits. Ask for **topics only** and choose a region. The first step needs web search. A full production also needs media tools, storage and independent review.

## What you get

| Step | What the assistant does |
| --- | --- |
| 1. Pick | Researches five ideas, cites their regional inspiration and waits for a number, title, new idea or `more`. |
| 2. Write | Checks the local variant, separates folklore from fiction and writes a timed Roman Hindi script. The default is one 75–85 second story. A fresh critic reviews the script. |
| 3. Record | Tests names and difficult Hindi words, then records dialogue with consistent voices and measured pauses. Uses connected ElevenLabs when available and authorized. |
| 4. Animate | Locks character references, tests difficult movements, directs full-screen 3D shots and synchronizes music, ambience, effects and captions. |
| 5. Check | Targets a 1080 × 1920, 30 fps MP4 and matching UTF-8 Devanagari SRT. Checks the actual export and saves an independent review report. |
| 6. Package | Creates separate Hinglish covers, titles, captions or descriptions, tags and pinned comments for Instagram Reels and YouTube Shorts. |

The assistant coordinates the work. The included Python tools handle checkpoints, subtitles and technical checks. They cannot synthesize speech, animate a scene or certify a review. Results depend on the host's capabilities and your budget. A review stays **UNAPPROVED** when evidence is missing or a required score is below 10/10. Each revised version needs its own review. Nothing posts automatically.

## Get the files

Clone this repository or use **Code → Download ZIP** and extract it. Keep the hidden `.agents` directory. Run terminal commands from the folder containing this README.

```sh
git clone https://github.com/nishad8898/horror-reel.git
cd horror-reel
```

Use **Python 3.10+**. On Windows try `py` in place of `python`. On macOS and Linux try `python3`. The installer and offline tests use the standard library. For video checks, install [FFmpeg](https://ffmpeg.org/download.html) with the `showinfo` and `ebur128` filters. Review [the workflow](.agents/skills/horror-reel/SKILL.md) and scripts before installing.

Choose one installation scope. Run only the command for your assistant. For a **single project**, replace `--user` with `--project "PATH_TO_EXISTING_PROJECT"`. Add `--dry-run` to preview the destination. You can also copy the entire [horror-reel folder](.agents/skills/horror-reel/) manually to the location in the table.

| Assistant | All projects on this computer | One project |
| --- | --- | --- |
| Codex | `~/.agents/skills/horror-reel` | `.agents/skills/horror-reel` |
| Claude Code | `~/.claude/skills/horror-reel` | `.claude/skills/horror-reel` |
| Gemini CLI | `~/.gemini/skills/horror-reel` | `.gemini/skills/horror-reel` |
| GitHub Copilot | `~/.copilot/skills/horror-reel` | `.github/skills/horror-reel` |

Here `~` means your home folder. Codex, Gemini CLI and Copilot can also discover the shared `.agents/skills` layout. If your assistant already lists the skill, skip the second installation.

## Codex

**Fastest test** — open the cloned folder as a project. Start a new local Codex chat. In the CLI or IDE use `/skills` or type `$` and choose `horror-reel`. For real productions use a separate private workspace.

**For new projects** — run this once in the cloned folder.

```sh
python install.py codex --user
```

Alternatively, ask Codex with network access to perform the installation.

```text
$skill-installer Install the skill from https://github.com/nishad8898/horror-reel/tree/main/.agents/skills/horror-reel for my user. Preserve any existing customizations.
```

Open your private project and start a fresh chat. If the skill is missing, restart Codex and check the installed location. In ChatGPT, use the skill picker if the skill is available there. Connecting GitHub alone does not copy a local installation, previous reviews or project files to another environment.

**First prompt**

```text
Use $horror-reel. Start a new full reel. Show me five researched Indian folk-horror topics and wait for my pick. Use natural Hindi, Devanagari subtitles and Hinglish covers. Do not spend credits until I approve a budget.
```

Reply with a number such as `3`. For a new menu reply `more`. If you ask for a full reel, your selection carries through the remaining stages within your permissions. For a fresh chat that should carry earlier lessons, use the prompts [below](#resume-or-reuse-a-report).

[Codex skill discovery and installation](https://developers.openai.com/codex/skills/)

## Claude Code

1. Run `python install.py claude --user` from this repository.
2. Open Claude Code in a private work folder. Type `/` and look for `horror-reel`. Restart the session if needed.
3. Enter the following command in Claude Code.

```text
/horror-reel Start a new reel about a village railway station. Offer five researched choices first. Wait for my selection. No paid generation yet.
```

After selection, use the same private folder across sessions. To continue, use `/horror-reel Resume station-night from my existing ReelProjects folder. Check outstanding jobs first.` Replace the example name with your saved project name.

[Claude Code skills](https://code.claude.com/docs/en/skills)

## Gemini

### Gemini web app

1. Open [Gemini](https://gemini.google.com/), go to **Gems** and create a new Gem named **Hindi Horror Reel Studio**.
2. Copy the body of [SKILL.md](.agents/skills/horror-reel/SKILL.md) below the two `---` lines into **Instructions**. Add [production.md](.agents/skills/horror-reel/references/production.md) and [resume.md](.agents/skills/horror-reel/references/resume.md) as **Knowledge**. If your account does not accept Markdown, save plain-text copies.
3. Save the Gem. Ask `Give me five researched Hindi horror reel ideas. Wait for my choice. Topics only.`
4. If local tools or persistent files are unavailable, save the private handoff described below. Use a capable production environment for rendering, audio checks and independent review.

[Google's guide to Gems](https://support.google.com/gemini/answer/15146780)

### Gemini CLI and Google Antigravity

If you already have working Gemini CLI access, run `python install.py gemini --user`. In Gemini CLI run `/skills reload`, then `/skills list`. Ask in plain language.

```text
Activate horror-reel. Give me five researched topics from the Konkan coast. Save the menu privately and wait for my choice.
```

Google has [changed consumer access to Gemini CLI](https://developers.google.com/gemini-code-assist/docs/deprecations/code-assist-individuals). If using **Antigravity**, open the cloned workspace or copy the skill into the private project's `.agents/skills/horror-reel` folder. Use the same plain-language request.

[Gemini CLI skills](https://geminicli.com/docs/cli/skills/) · [Google Antigravity skills](https://antigravity.google/docs/skills/)

## Other assistants

- **GitHub Copilot** — open this repository in a [supported agent environment](https://docs.github.com/en/copilot/concepts/customizations/agent-skills) or run `python install.py copilot --user`. In agent chat ask it to use `horror-reel` for five ideas.
- **Other Agent Skills clients** — import the complete `horror-reel` folder from `.agents/skills` using the client's supported location. Keep the relative folders intact.
- **Chat-only tools** — attach the three Markdown files linked under Gemini web. Ask the assistant to follow the workflow and state which stages it can execute. Save its checkpoint and reattach it next time. If the tool lacks browsing, independent reviewers or media generation, those stages remain pending.

## Resume or reuse a report

**Keep the skill and your work separate.** Store private production data in a durable folder such as `D:\Reels\ReelProjects` or `~/Movies/ReelProjects`. Give the assistant access to it. Pick a short project name such as `station-night`. The journal keeps selections, stage history, versions, outstanding requests and lessons. Media and reports live alongside it.

| Goal | Prompt to paste in a new Codex chat |
| --- | --- |
| Continue the same film | `Use $horror-reel. Resume station-night from [absolute path to ReelProjects]. Verify assets and check all existing jobs before generating anything. Continue at the first unfinished step.` |
| New film with old feedback | `Use $horror-reel. Read the lessons in [absolute path to ReelProjects] and the private review for [old project]. Start a separate new project. Apply relevant checks, keep the story original and show five researched topics. Wait for my pick.` |
| Only a report is available | `Use $horror-reel. Read the attached review. Turn each relevant issue into an open check with evidence, a fix and a retest. Start a fresh reel with five new topics. No media spending yet.` |
| Save before closing | `Checkpoint this project. Tell me the project name, private folder, last completed shot, unresolved jobs and exact next action. Verify the handoff files.` |

Replace the bracketed text with your actual path or project name. Other clients can substitute their own invocation. A report can guide a new project. To continue an in-progress production you also need its saved state, assets and provider receipts.

1. **Same machine** — open the same private workspace, or provide the absolute path to your existing studio. If access is restricted, open the private folder as the workspace.
2. **New computer or cloud workspace** — close active writers. Back up the entire private `ReelProjects` directory including `reels.sqlite3`, the project folders and any externally stored assets. Restore to a private empty location. Reconnect authorized services and verify outstanding jobs before any paid retry.
3. **No file system** — carry a private JSON checkpoint, a lessons file, a restart note, reports and artifact references between chats. Ask what remains unverifiable. Never include passwords, API keys or expiring download links.

Feedback becomes a private test for the next reel. For instance, if a place name sounded wrong, save the corrected pronunciation, audition it in context and verify the new take before making the full voice track. A new project inherits relevant checks. It starts with its own story and no scores.

## Maintenance and verification

- For updates, run `git pull --ff-only` in the clone. If you installed a copy, back up any edits and move the previous skill folder aside before reinstalling. The installer will stop on different files. Keep your private studio in place.
- To remove a copied installation, move only its `horror-reel` skill folder outside the discovery directory. Keep your project history.
- Run `python -m unittest discover -s tests -v` from the repository root. Tests use temporary fixtures and make no provider calls.
- Consult the [production checklist](.agents/skills/horror-reel/references/production.md) and [private journal protocol](.agents/skills/horror-reel/references/resume.md) for the commands, scoring rules and recovery steps.

Never commit personal stories, renders, account information, provider receipts or private reports. Inspect the staged file list before contributing. This repository contains the reusable workflow and local utilities. Voice, image, video, music and other service access must be arranged separately by each user.

[MIT License](LICENSE)

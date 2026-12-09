---
name: chat2code
description: |
  Move work that started in a claude.ai chat into Claude Code on this machine. Reads the whole conversation and its project docs through Claude in Chrome, brings the files the chat produced into a local git repository, checks that generated outputs reproduce, writes CLAUDE.md and a first-task handoff, and starts a new Claude Code session in that repository from the Terminal panel.
  Use when the user shares a claude.ai/chat/<id> link and wants to continue that work in Claude Code ("このチャットをクロードコードに移行したい", "claude.ai の会話を引き継いで", "チャットから Claude Code へ移す", "chat2code"), or asks whether Claude can read a claude.ai chat in order to take it over.
  Not for summarizing a chat without moving the work, and not for handing off between Claude Code sessions (compact-prep, session-recap).
argument-hint: "<claude.ai chat URL> [repository name]"
---

# chat2code

The chat's tools ran in a sandbox (`/home/claude/...`, `/mnt/user-data/...`).
None of those files are on this machine, and the chat's reasoning lives only in the conversation.
This skill moves both: the files into a git repository, the knowledge into `CLAUDE.md`.

## Requirements

- Claude in Chrome connected, signed in to claude.ai as the user
- The Terminal panel tools (`run_in_terminal`, `read_terminal`) to start the new session. Without them, give the user the command to run.

## 1. Read the chat

1. Load the Chrome tools in one ToolSearch call: `tabs_context_mcp`, `tabs_create_mcp`, `navigate`, `javascript_tool`, `get_page_text`, `tabs_close_mcp`.
   Open the chat URL in a new tab.
2. Read [scripts/transcript.js](scripts/transcript.js) and pass its text to `javascript_tool`.
   It returns a one-line summary and replaces the page with the transcript.
3. Call `get_page_text` with `max_chars` above the character count in the summary.
   - On the untouched chat page, `get_page_text` returns only the last reply.
   - `javascript_tool` truncates return values at a few thousand characters. Never return the transcript from it.
4. Read the whole transcript and extract:
   - the goal, and the decisions with their reasons
   - facts that were measured or verified, and how
   - corrections: a later reply that reverses an earlier one wins
   - the state of each deliverable, and what only the user can do (physical tests, uploads)
5. Close the tab. Its page body was replaced.

The script calls the endpoints the claude.ai web app itself uses, with the user's own session, for the user's own conversation.
They are undocumented and may change.
If they fail, fall back to the user's data export (claude.ai Settings, Privacy, Export data) or ask the user to paste the chat.

## 2. Collect the files

- The transcript ends with "files sent to the user": the files the user can download from file cards in the chat. The newest bundle is usually the one to take.
- Look in the user's Downloads folder. Match names and dates against the list to tell which version the user already has.
- Ask the user to download what is missing. Name the reply by its time (the transcript shows UTC; convert to the user's time zone) and the file name.
  Wait for the file with a background `until` loop on the Downloads folder instead of asking again.
- A file that was never sent can be rebuilt from [scripts/file-writes.js](scripts/file-writes.js) (set `PATH_FILTER`, reload the chat tab first).
  Replay the writes and edits in order.
  Files made by shell commands or by running code are not in it. Regenerate those by running the code.

## 3. Create the repository

- Choose the location by the user's conventions (for example the ghq root). `git init` on the default branch.
- Extract downloads into a new empty scratch folder, read them, then copy them into the repository.
- Recreate the environment with the project's package manager. The sandbox usually installed packages with plain `pip`.
- Run the code that generated the deliverables and compare the result with the downloaded copies.
  Compare content, not bytes: headers and timestamps differ. For meshes compare volume and bounds; for text, diff.
- Grep the code for sandbox paths (`/home/claude`, `/mnt/user-data`, `/tmp/outputs`) and record each hit as a known issue.
- Retry sources the chat could not reach. Its sandbox network is restricted, so a source it could only read through the browser may be reachable with `curl` here.
- Keep reproducible outputs out of git. Commit images and data that nothing in the repository can regenerate.

## 4. Write CLAUDE.md and the handoff

Use the skeletons in [references/templates.md](references/templates.md).

- `CLAUDE.md` must stand alone for a session that never saw the chat.
  Record verified facts with how they were verified, the properties the outputs must keep, and a status table that separates "tested physically", "checked by code", and "not checked".
- Put the chat URL in `CLAUDE.md` only when the repository is private.
- `.claude/handoff.md` holds the first tasks for the new session, in order, each with a done criterion. Add it to `.gitignore`.
  End it with a question back to the user for outward-facing steps (creating a remote, pushing, publishing).
- Commit.

## 5. Start the new session

1. Call `run_in_terminal` with `cwd` set to the repository and this command:

   ```
   claude "Read CLAUDE.md and .claude/handoff.md, then work through the tasks in handoff.md in order."
   ```

   The terminal tool accepts printable ASCII only, which is why the request itself lives in `handoff.md`.
2. On the first run in a folder, Claude Code asks whether to trust it.
   Only the user may answer this prompt; do not answer it for them, even when asked.
   Show the terminal pane and tell them: click into the tab, press Down once to "Yes, I trust this folder", then Enter.
3. Call `read_terminal` and confirm that the session read `CLAUDE.md` and started the first task.

## Completion receipt

- repository path and commit
- what came over and what did not, with the reason
- the reproduction result
- a link to the terminal tab and what the session is doing
- what only the user can do next

// Fallback for files that exist only in the chat's sandbox. Run with Claude in
// Chrome's javascript_tool in a tab that shows the chat, after reloading it.
// It renders the full input of every file-writing tool call, oldest first,
// inside <article> for get_page_text. Replay them in order to rebuild a file:
// a Write/create_file sets the whole file, an Edit/str_replace changes part of it.
// Files the chat built with shell commands (heredocs, sed, generated outputs)
// appear only as Bash inputs; search the transcript for those.
//
// Set PATH_FILTER to a substring of the sandbox path to keep one file or folder.
const PATH_FILTER = "";

const id = location.pathname.split("/").filter(Boolean).pop();
const orgs = await fetch("/api/organizations").then((r) => r.json());
let conv = null;
for (const o of orgs) {
  const r = await fetch(
    `/api/organizations/${o.uuid}/chat_conversations/${id}` +
      "?tree=True&rendering_mode=messages&render_all_tools=true",
  );
  if (r.ok) {
    conv = await r.json();
    break;
  }
}
if (!conv) throw new Error(`conversation ${id} not found in any organization`);

const WRITE_TOOLS = /^(Write|Edit|MultiEdit|create_file|str_replace)$/;
const out = [];
let count = 0;
conv.chat_messages.forEach((m, i) => {
  for (const b of m.content ?? []) {
    if (b.type !== "tool_use") continue;
    const name = b.name.replace(/^mcp__.+?__/, "");
    const inp = b.input ?? {};
    const path = String(inp.file_path ?? inp.path ?? "");
    if (!WRITE_TOOLS.test(name) || !path.includes(PATH_FILTER)) continue;
    count += 1;
    out.push(`===== [${i}] ${name} ${path} =====`);
    if (typeof inp.content === "string" || typeof inp.file_text === "string") {
      out.push(inp.content ?? inp.file_text);
    } else {
      out.push(JSON.stringify(inp, null, 2));
    }
    out.push("");
  }
});

document.body.innerHTML = "";
const article = document.createElement("article");
const pre = document.createElement("pre");
pre.textContent = out.join("\n");
article.appendChild(pre);
document.body.appendChild(article);

`${count} file writes${PATH_FILTER ? ` matching "${PATH_FILTER}"` : ""}`;

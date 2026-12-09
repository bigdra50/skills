// Run with Claude in Chrome's javascript_tool in a tab that shows the chat
// (https://claude.ai/chat/<id>). It reads the conversation through the same
// endpoints the claude.ai web app calls with the user's own session, then
// replaces the page body with a plain-text transcript inside <article>.
// Read the transcript with get_page_text (javascript_tool truncates long
// return values). Reload the tab to get the chat UI back.
//
// The endpoints are internal to claude.ai and may change without notice.

const id = location.pathname.split("/").filter(Boolean).pop();
const orgs = await fetch("/api/organizations").then((r) => r.json());
let conv = null;
let org = null;
for (const o of orgs) {
  const r = await fetch(
    `/api/organizations/${o.uuid}/chat_conversations/${id}` +
      "?tree=True&rendering_mode=messages&render_all_tools=true",
  );
  if (r.ok) {
    conv = await r.json();
    org = o.uuid;
    break;
  }
}
if (!conv) throw new Error(`conversation ${id} not found in any organization`);

let docs = [];
if (conv.project_uuid) {
  const r = await fetch(`/api/organizations/${org}/projects/${conv.project_uuid}/docs`);
  if (r.ok) docs = await r.json();
}

const short = (v, n = 300) => {
  const s = typeof v === "string" ? v : JSON.stringify(v);
  return s.length > n ? `${s.slice(0, n)}…(+${s.length - n})` : s;
};
const WRITE_TOOLS = /^(Write|Edit|MultiEdit|create_file|str_replace)$/;

const lines = [];
const delivered = [];
const writes = [];
lines.push(`# ${conv.name}`);
lines.push(`conversation: ${id}`);
lines.push(`project: ${conv.project_uuid ?? "-"}`);
lines.push(`messages: ${conv.chat_messages.length}`);

conv.chat_messages.forEach((m, i) => {
  lines.push("", `===== [${i}] ${m.sender} ${m.created_at} =====`);
  for (const b of m.content ?? []) {
    if (b.type === "text") {
      lines.push(b.text);
    } else if (b.type === "tool_use") {
      const name = b.name.replace(/^mcp__.+?__/, "");
      const inp = b.input ?? {};
      const path = inp.file_path ?? inp.path;
      if (WRITE_TOOLS.test(name)) {
        writes.push(`[${i}] ${name} ${path}`);
        lines.push(`  <tool ${name}> ${path}`);
      } else {
        lines.push(`  <tool ${name}> ${short(inp)}`);
      }
    } else if (b.type === "tool_result") {
      const text = (b.content ?? []).map((c) => c.text ?? "").join("");
      for (const mm of text.matchAll(/(\S+) → file_uuid: ([0-9a-f-]+)/g)) {
        delivered.push(`[${i}] ${m.created_at} ${mm[1]}`);
      }
    }
  }
  for (const f of m.files_v2 ?? m.files ?? []) {
    lines.push(`  <file> ${f.file_name} (${f.size_bytes ?? "?"} bytes)`);
  }
  for (const a of m.attachments ?? []) {
    lines.push(`  <attachment> ${a.file_name || "(pasted text)"}`);
    if (a.extracted_content) lines.push(a.extracted_content);
  }
});

lines.push("", "===== files sent to the user (newest last) =====", ...delivered);
lines.push("", "===== files written by tools (newest last) =====", ...writes);
for (const d of docs) {
  lines.push("", `===== project doc: ${d.file_name} =====`, d.content);
}

const text = lines.join("\n");
document.body.innerHTML = "";
const article = document.createElement("article");
const pre = document.createElement("pre");
pre.textContent = text;
article.appendChild(pre);
document.body.appendChild(article);

`${conv.name}: ${conv.chat_messages.length} messages, ${text.length} chars, ` +
  `${delivered.length} files sent, ${writes.length} tool writes, ${docs.length} project docs`;

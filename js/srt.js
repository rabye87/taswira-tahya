// 📝 9.0 the writing as a file that every other program and platform reads (.srt), out and in (.vtt too)
const two = (v, n = 2) => String(Math.floor(v)).padStart(n, "0"), stamp = t => { const ms = Math.round(Math.max(0, t) * 1000); return `${two(ms / 3600000)}:${two(ms / 60000 % 60)}:${two(ms / 1000 % 60)},${two(ms % 1000, 3)}`; };
// l: [{ at, d, text }] -> the text of the file
export function write(l) { return l.filter(x => x.text?.trim() && x.d > .05).sort((a, b) => a.at - b.at).map((x, i, all) => { const end = x.at + x.d, nx = all[i + 1]; return `${i + 1}\r\n${stamp(x.at)} --> ${stamp(nx && nx.at > x.at + .05 ? Math.min(end, nx.at) : end)}\r\n${x.text.replace(/\*/g, "").trim()}\r\n`; }).join("\r\n"); }
const sec = s => { const m = s.trim().match(/^(?:(\d{1,3}):)?(\d{1,2}):(\d{1,2})(?:[.,](\d{1,3}))?/); return m ? (+m[1] || 0) * 3600 + +m[2] * 60 + +m[3] + (m[4] ? +m[4].padEnd(3, "0") / 1000 : 0) : null; };
// the text of a file -> [{ at, d, text }], in order; what isn't a line is left out
export function read(text) {
  const out = []; for (const b of String(text).slice(0, 2e6).replace(/^\ufeff/, "").replace(/\r\n?/g, "\n").split(/\n\s*\n/)) { const l = b.split("\n"), i = l.findIndex(x => x.includes("-->")); if (i < 0) continue; const [a, z] = l[i].split("-->").map(sec); if (a == null || z == null || z <= a) continue;
    const t = l.slice(i + 1).join(" ").replace(/<[^>]*>|\{\\[^}]*\}/g, "").replace(/&nbsp;/g, " ").replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/\s+/g, " ").trim().slice(0, 200); if (t) out.push({ at: a, d: z - a, text: t }); if (out.length >= 1500) break; }
  if (!out.length) throw new Error("ما لقيتش كتابة في الملف هذا. لازمو يكون ‎.srt ولا ‎.vtt"); return out.sort((a, b) => a.at - b.at);
}

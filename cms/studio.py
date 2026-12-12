"""Local StoryKids CMS Studio — browser UI for inspecting & iterating on stories, scenes, prompts, images, and audio."""

from __future__ import annotations

import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from cms.builder import WEB_SRC_DIR, build_static_site
from cms.db import StoryCMS
from cms.imagen import compose_nano_banana_prompt, generate_story_images
from cms.tts import synthesize_story_audio
from cms.world import load_world_data

STUDIO_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>StoryKids CMS Studio</title>
  <style>
    :root {
      --bg: #faf7f2; --card: #ffffff; --ink: #1f2430; --muted: #667085;
      --accent: #f97316; --teal: #0d9488; --border: #e7dfd5;
      --ok: #16a34a; --warn: #d97706; --err: #dc2626;
    }
    * { box-sizing: border-box; }
    body { margin: 0; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; background: var(--bg); color: var(--ink); }
    header {
      position: sticky; top: 0; z-index: 10; background: #fff; border-bottom: 1px solid var(--border);
      padding: 12px 20px; display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
    }
    header h1 { margin: 0; font-size: 1.15rem; display: flex; align-items: center; gap: 8px; }
    .toolbar { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    select, button, textarea, input {
      font: inherit; border-radius: 8px; border: 1px solid var(--border); padding: 7px 12px; background: #fff;
    }
    button { cursor: pointer; font-weight: 600; transition: .15s; }
    button.primary { background: var(--accent); color: #fff; border-color: var(--accent); }
    button.teal { background: var(--teal); color: #fff; border-color: var(--teal); }
    button:hover { filter: brightness(0.95); }
    main { max-width: 1200px; margin: 20px auto; padding: 0 16px 60px; }
    .meta-card { background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 16px; margin-bottom: 18px; }
    .scene-card {
      background: var(--card); border: 1px solid var(--border); border-radius: 16px; padding: 16px;
      margin-bottom: 18px; display: grid; grid-template-columns: 320px 1fr; gap: 18px;
    }
    @media (max-width: 820px) { .scene-card { grid-template-columns: 1fr; } }
    .scene-img-box { display: flex; flex-direction: column; gap: 10px; }
    .scene-img-box img { width: 100%; aspect-ratio: 4/3; object-fit: cover; border-radius: 12px; background: #f3ede4; border: 1px solid var(--border); }
    .badge { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 0.75rem; font-weight: 700; }
    .badge.current { background: #dcfce7; color: var(--ok); }
    .badge.stale { background: #fef3c7; color: var(--warn); }
    .badge.missing, .badge.no-script { background: #fee2e2; color: var(--err); }
    .section-label { font-size: 0.78rem; font-weight: 700; text-transform: uppercase; letter-spacing: .04em; color: var(--muted); margin: 10px 0 4px; }
    textarea { width: 100%; min-height: 74px; resize: vertical; line-height: 1.45; }
    .lang-block { border: 1px solid var(--border); border-radius: 10px; padding: 10px 12px; margin-top: 8px; background: #fcfaf7; }
    .row { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
    audio { width: 100%; height: 34px; margin-top: 6px; }
    #toast {
      position: fixed; bottom: 20px; right: 20px; background: #1f2430; color: #fff;
      padding: 10px 16px; border-radius: 10px; opacity: 0; pointer-events: none; transition: .2s;
    }
    #toast.show { opacity: 1; }
  </style>
</head>
<body>
  <header>
    <h1>StoryKids CMS Studio</h1>
    <div class="toolbar">
      <select id="storySelect"></select>
      <button class="teal" id="synthAllBtn">Synthesize Stale Audio</button>
      <button class="primary" id="buildBtn">Build Static Site</button>
      <a href="/admin"><button>World &amp; Characters Admin</button></a>
      <a href="/preview/index.html" target="_blank"><button>Open Reader Preview</button></a>
    </div>
  </header>
  <main id="app"><p>Loading CMS...</p></main>
  <div id="toast"></div>

  <script>
    const toast = (msg) => {
      const el = document.getElementById('toast');
      el.textContent = msg;
      el.classList.add('show');
      setTimeout(() => el.classList.remove('show'), 2600);
    };

    async function api(path, opts = {}) {
      const res = await fetch(path, {
        headers: { 'Content-Type': 'application/json' },
        ...opts,
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Request failed');
      return data;
    }

    let currentSlug = null;

    async function loadStories() {
      const stories = await api('/api/stories');
      const sel = document.getElementById('storySelect');
      sel.innerHTML = stories.map(s => {
        const title = (s.translations[s.default_lang] || Object.values(s.translations)[0] || {}).title || s.slug;
        return `<option value="${s.slug}">${title} (${s.status})</option>`;
      }).join('');
      if (stories.length) {
        currentSlug = currentSlug || stories[0].slug;
        sel.value = currentSlug;
        await loadStory(currentSlug);
      } else {
        document.getElementById('app').innerHTML = '<div class="meta-card">No stories yet. Import one with <code>python -m cms import</code>.</div>';
      }
    }

    async function loadStory(slug) {
      currentSlug = slug;
      const story = await api(`/api/stories/${slug}`);
      const main = document.getElementById('app');
      const t = story.translations[story.default_lang] || {};
      let html = `
        <div class="meta-card">
          <div class="row">
            <div>
              <h2 style="margin:0 0 4px">${t.title || story.slug}</h2>
              <div style="color:var(--muted);font-size:0.9rem">${t.summary || ''}</div>
            </div>
            <div>
              <span class="badge current">${story.status}</span>
              <span class="badge" style="background:#e0f2fe;color:#0369a1">Ages ${story.age_group}</span>
              <span class="badge" style="background:#f3e8ff;color:#7e22ce">${story.languages.join(', ')}</span>
            </div>
          </div>
          <div class="section-label">Art Style Bible</div>
          <div style="font-size:0.88rem;color:#344054">${story.art_style_bible || '—'}</div>
        </div>
      `;

      for (const sc of story.scenes) {
        const imgUrl = sc.image ? `/content/${story.slug}/${sc.image.file_path}?v=${sc.image.version}` : '';
        const promptText = sc.image_prompt ? sc.image_prompt.prompt_text : '';
        const promptV = sc.image_prompt ? `v${sc.image_prompt.version}` : 'none';
        const imgV = sc.image ? `v${sc.image.version}` : 'none';
        html += `
          <div class="scene-card" data-scene="${sc.scene_number}">
            <div class="scene-img-box">
              <div class="row">
                <strong>Scene ${sc.scene_number}: ${sc.title}</strong>
                <span class="badge ${sc.readiness.image}">Img ${imgV} · ${sc.readiness.image}</span>
              </div>
              ${imgUrl ? `<img src="${imgUrl}" alt="${sc.title}" />` : `<div style="aspect-ratio:4/3;background:#f3ede4;border-radius:12px;display:grid;place-items:center;color:var(--muted)">No Image</div>`}
              <div class="row">
                <span class="section-label" style="margin:0">Image Prompt (${promptV})</span>
                <span class="badge ${sc.readiness.prompt}">${sc.readiness.prompt}</span>
              </div>
              <textarea id="prompt-${sc.scene_number}">${promptText.replace(/</g, '&lt;')}</textarea>
              <div class="row">
                <button onclick="savePrompt(${sc.scene_number})">Save Prompt (New Version)</button>
              </div>
            </div>
            <div>
              <div class="section-label" style="margin-top:0">Narrative Beat & Staging</div>
              <div style="font-size:0.88rem;color:#475467;margin-bottom:10px">
                ${sc.narrative_beat || ''} · <em>${sc.setting}</em> · Mood: <strong>${sc.mood}</strong>
              </div>
              <div class="section-label">Multi-Language Scripts & Audio</div>
              ${story.languages.map(lang => {
                const script = sc.scripts[lang];
                const audio = sc.audio[lang];
                const aStat = sc.readiness.audio[lang] || 'missing';
                const audioUrl = audio ? `/content/${story.slug}/${audio.file_path}?v=${audio.version}` : '';
                return `
                  <div class="lang-block">
                    <div class="row">
                      <strong>${lang.toUpperCase()}</strong>
                      <div>
                        <span class="badge" style="background:#eef2ff;color:#3730a3">Script v${script ? script.version : 0}</span>
                        <span class="badge ${aStat}">Audio ${audio ? 'v'+audio.version : 'none'} · ${aStat}</span>
                      </div>
                    </div>
                    <textarea id="script-${sc.scene_number}-${lang}" style="margin-top:6px;min-height:56px">${script ? script.narration_text.replace(/</g, '&lt;') : ''}</textarea>
                    <div class="row" style="margin-top:6px">
                      <button onclick="saveScript(${sc.scene_number}, '${lang}')">Save ${lang.toUpperCase()} Script</button>
                      <button class="teal" onclick="synthAudio(${sc.scene_number}, '${lang}')">Synthesize ${lang.toUpperCase()} Audio</button>
                    </div>
                    ${audioUrl ? `<audio controls src="${audioUrl}"></audio>` : ''}
                  </div>
                `;
              }).join('')}
            </div>
          </div>
        `;
      }
      main.innerHTML = html;
    }

    window.saveScript = async (sceneNum, lang) => {
      const text = document.getElementById(`script-${sceneNum}-${lang}`).value.trim();
      await api(`/api/stories/${currentSlug}/scenes/${sceneNum}/script`, {
        method: 'POST',
        body: JSON.stringify({ lang, narration_text: text }),
      });
      toast(`Saved Scene ${sceneNum} (${lang.toUpperCase()}) script!`);
      await loadStory(currentSlug);
    };

    window.savePrompt = async (sceneNum) => {
      const prompt_text = document.getElementById(`prompt-${sceneNum}`).value.trim();
      await api(`/api/stories/${currentSlug}/scenes/${sceneNum}/prompt`, {
        method: 'POST',
        body: JSON.stringify({ prompt_text }),
      });
      toast(`Saved Scene ${sceneNum} prompt (image marked stale).`);
      await loadStory(currentSlug);
    };

    window.synthAudio = async (sceneNum, lang) => {
      toast(`Synthesizing Scene ${sceneNum} (${lang.toUpperCase()})...`);
      await api(`/api/stories/${currentSlug}/audio/synth`, {
        method: 'POST',
        body: JSON.stringify({ scene_number: sceneNum, lang }),
      });
      toast(`Synthesized Scene ${sceneNum} (${lang.toUpperCase()})!`);
      await loadStory(currentSlug);
    };

    document.getElementById('storySelect').addEventListener('change', (e) => loadStory(e.target.value));
    document.getElementById('synthAllBtn').addEventListener('click', async () => {
      toast('Synthesizing stale audio...');
      const r = await api(`/api/stories/${currentSlug}/audio/synth`, {
        method: 'POST',
        body: JSON.stringify({ only_stale: true }),
      });
      toast(`Synthesized ${r.synthesized.length} track(s).`);
      await loadStory(currentSlug);
    });
    document.getElementById('buildBtn').addEventListener('click', async () => {
      toast('Building static website...');
      const r = await api('/api/build', { method: 'POST', body: JSON.stringify({ include_drafts: true }) });
      toast(`Built ${r.stories_built} story(ies) into dist/!`);
    });

    loadStories();
  </script>
</body>
</html>
"""


def run_studio_server(cms: StoryCMS, *, host: str = "127.0.0.1", port: int = 8765, dist_dir: Path | None = None) -> None:
    dist_path = dist_dir or (cms.db_path.parent.parent / "dist")

    class Handler(BaseHTTPRequestHandler):
        def _send_json(self, status: int, data: Any) -> None:
            raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _send_file(self, file_path: Path) -> None:
            if not file_path.exists() or not file_path.is_file():
                self.send_error(404, "File not found")
                return
            mime, _ = mimetypes.guess_type(str(file_path))
            raw = file_path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", mime or "application/octet-stream")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _read_json(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length else b"{}"
            return json.loads(raw.decode("utf-8"))

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path

            if path == "/" or path == "/studio":
                raw = STUDIO_HTML.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return

            if path == "/admin" or path == "/admin.html":
                self._send_file(WEB_SRC_DIR / "admin.html")
                return

            if path == "/api/world":
                try:
                    self._send_json(200, load_world_data())
                except Exception as exc:
                    self._send_json(500, {"error": str(exc)})
                return

            if path.startswith(("/css/", "/js/", "/assets/")):
                target = (WEB_SRC_DIR / path.lstrip("/")).resolve()
                if str(target).startswith(str(WEB_SRC_DIR.resolve())) and target.is_file():
                    self._send_file(target)
                    return

            if path == "/api/stories":
                self._send_json(200, cms.list_stories())
                return

            if path.startswith("/api/stories/"):
                parts = [p for p in path.split("/") if p]
                slug = parts[2]
                try:
                    if len(parts) == 3:
                        self._send_json(200, cms.get_full_story(slug))
                        return
                    if len(parts) == 5 and parts[3] == "prompt-composed":
                        sc_num = int(parts[4])
                        full = cms.get_full_story(slug)
                        sc = next(s for s in full["scenes"] if s["scene_number"] == sc_num)
                        self._send_json(200, {"prompt": compose_nano_banana_prompt(full, sc)})
                        return
                except Exception as exc:
                    self._send_json(400, {"error": str(exc)})
                    return

            if path.startswith("/content/"):
                rel = path[len("/content/"):]
                target = (cms.content_dir / rel).resolve()
                if str(target).startswith(str(cms.content_dir.resolve())):
                    self._send_file(target)
                    return

            if path.startswith("/preview/"):
                rel = path[len("/preview/"):] or "index.html"
                target = (dist_path / rel).resolve()
                if str(target).startswith(str(dist_path.resolve())):
                    self._send_file(target)
                    return

            self.send_error(404)

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            try:
                body = self._read_json()
                if path == "/api/build":
                    res = build_static_site(
                        cms, dist_dir=dist_path, include_drafts=bool(body.get("include_drafts", False))
                    )
                    self._send_json(200, res)
                    return

                parts = [p for p in path.split("/") if p]
                if len(parts) >= 4 and parts[0] == "api" and parts[1] == "stories":
                    slug = parts[2]
                    if len(parts) == 6 and parts[3] == "scenes" and parts[5] == "script":
                        sc_num = int(parts[4])
                        saved = cms.save_scene_script(
                            slug, sc_num, body["lang"], body["narration_text"], audio_script=body.get("audio_script")
                        )
                        self._send_json(200, saved)
                        return
                    if len(parts) == 6 and parts[3] == "scenes" and parts[5] == "prompt":
                        sc_num = int(parts[4])
                        saved = cms.save_image_prompt(slug, sc_num, body["prompt_text"])
                        self._send_json(200, saved)
                        return
                    if len(parts) == 5 and parts[3] == "audio" and parts[4] == "synth":
                        out = synthesize_story_audio(
                            cms,
                            slug,
                            scene_number=body.get("scene_number"),
                            lang=body.get("lang"),
                            only_stale=bool(body.get("only_stale", False)),
                        )
                        self._send_json(200, {"synthesized": out})
                        return
                    if len(parts) == 5 and parts[3] == "image" and parts[4] == "generate":
                        out = generate_story_images(
                            cms,
                            slug,
                            scene_number=body.get("scene_number"),
                            only_stale=bool(body.get("only_stale", False)),
                        )
                        self._send_json(200, {"generated": out})
                        return

                self._send_json(404, {"error": "Endpoint not found"})
            except Exception as exc:
                self._send_json(400, {"error": str(exc)})

        def log_message(self, format: str, *args: Any) -> None:
            print(f"[studio] {format % args}")

    server = ThreadingHTTPServer((host, port), Handler)
    print(f"StoryKids CMS Studio running at http://{host}:{port}/")
    print(f"World & Character Admin at   http://{host}:{port}/admin")
    print(f"Reader preview available at  http://{host}:{port}/preview/index.html")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

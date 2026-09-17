#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
import shutil
from pathlib import Path
from typing import Any, Dict

HTML_TEMPLATE = '''<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>Judge User Study - Block A</title>
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <style>
    body { font-family: Arial, sans-serif; margin: 0; background: #f5f5f7; color: #222; }
    .wrap { max-width: 1080px; margin: 0 auto; padding: 24px; }
    .card { background: white; border-radius: 16px; padding: 20px; box-shadow: 0 6px 24px rgba(0,0,0,0.08); margin-bottom: 18px; }
    h1,h2,h3,p { margin-top: 0; }
    .muted { color: #666; }
    .hidden { display: none; }
    .progress { font-size: 14px; color: #555; margin-bottom: 10px; }
    .prompt { font-size: 28px; font-weight: bold; letter-spacing: 0.03em; }
    .eventText { font-size: 18px; line-height: 1.5; margin-top: 8px; }
    img.media { width: 100%; max-height: 560px; object-fit: contain; border-radius: 12px; background: #fafafa; }
    .mediaWrap { position: relative; display: flex; align-items: center; justify-content: center; }
    .navArrow {
      position: absolute;
      top: 50%;
      transform: translateY(-50%);
      width: 52px;
      height: 52px;
      border-radius: 999px;
      border: 1px solid #cbd5e1;
      background: rgba(255,255,255,0.95);
      color: #111827;
      font-size: 28px;
      line-height: 1;
      cursor: pointer;
      box-shadow: 0 4px 14px rgba(0,0,0,0.12);
      display: flex;
      align-items: center;
      justify-content: center;
      z-index: 5;
    }
    .navArrow:hover { background: #f8fafc; }
    .navArrow:disabled { opacity: 0.35; cursor: not-allowed; }
    .navArrow.left { left: 10px; }
    .navArrow.right { right: 10px; }
    .choiceRow { display: flex; gap: 10px; flex-wrap: wrap; }
    button.choice { padding: 12px 18px; border-radius: 10px; border: 1px solid #bbb; background: #fff; cursor: pointer; }
    button.choice.active { background: #1f6feb; color: white; border-color: #1f6feb; }
    textarea, input { width: 100%; padding: 12px; border-radius: 10px; border: 1px solid #bbb; box-sizing: border-box; }
    textarea { min-height: 84px; }
    .controls { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }
    .primary { background: #111827; color: white; border: none; padding: 12px 18px; border-radius: 10px; cursor: pointer; }
    .primary:disabled { background: #9aa0aa; cursor: not-allowed; }
    .ghost { background: white; color: #222; border: 1px solid #bbb; padding: 12px 18px; border-radius: 10px; cursor: pointer; }
    .pill { display: inline-block; padding: 4px 8px; border-radius: 999px; background: #eef2ff; color: #334155; font-size: 12px; margin-right: 6px; }
    .footer { font-size: 13px; color: #666; }
    .banner { background: #fff7ed; color: #9a3412; padding: 12px 14px; border-radius: 12px; border: 1px solid #fed7aa; margin-bottom: 16px; }
    .errorBox { background: #fef2f2; color: #991b1b; padding: 12px 14px; border-radius: 12px; border: 1px solid #fecaca; margin-bottom: 16px; white-space: pre-wrap; }
    .hintRow { font-size: 13px; color: #64748b; margin-top: 10px; }
    .langToggleRow { display:flex; justify-content:flex-end; gap:8px; margin-bottom:12px; }
    .langBtn { padding:8px 12px; border-radius:999px; border:1px solid #cbd5e1; background:#fff; cursor:pointer; font-size:13px; }
    .langBtn.active { background:#1f6feb; color:#fff; border-color:#1f6feb; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="banner" id="loginBanner">
      This is an offline local HTML study page. Your progress is auto-saved in the browser on this computer. When finished, click <b>Download Result JSON</b> and send the downloaded file back.
    </div>
    <div id="errorBox" class="errorBox hidden"></div>

    <div class="card" id="loginCard">
      <div class="langToggleRow">
        <button id="langEnBtn" class="langBtn" onclick="setUILang('en')">English</button>
        <button id="langZhBtn" class="langBtn" onclick="setUILang('zh')">中文</button>
      </div>
      <h1 id="loginTitle">Block A Annotation</h1>
      <p class="muted" id="loginSubtitle">Please enter a participant ID to start or resume.</p>
      <div style="margin:16px 0 18px 0; padding:16px; border-radius:12px; background:#f8fafc; border:1px solid #e5e7eb; line-height:1.55;">
        <div id="loginIntroTitle" style="font-weight:700; margin-bottom:8px;">What this study does</div>
        <div id="loginIntroBody" style="margin-bottom:10px;">
          In Block A, you will see one motion clip at a time together with a <b>verb</b> and a short <b>event text</b>.
          Your task is to decide whether the clip matches the described action.
        </div>
        <div id="loginHowTitle" style="font-weight:700; margin-bottom:8px;">How to answer</div>
        <ul style="margin:0 0 10px 20px; padding:0;">
          <li id="loginHow1">Choose <b>Yes</b> if the clip clearly matches the action described by the text.</li>
          <li id="loginHow2">Choose <b>No</b> if it does not match.</li>
          <li id="loginHow3">Choose <b>Unsure</b> if you cannot confidently decide.</li>
        </ul>
        <div id="loginKeyTitle" style="font-weight:700; margin-bottom:8px;">Keyboard shortcuts</div>
        <ul style="margin:0 0 10px 20px; padding:0;">
          <li id="loginKey1"><b>1</b> = Yes</li>
          <li id="loginKey2"><b>2</b> = No</li>
          <li id="loginKey3"><b>3</b> = Unsure</li>
          <li id="loginKey4"><b>Left / Right</b> = previous / next sample</li>
        </ul>
        <div id="loginFooter" style="font-size:13px; color:#6b7280;">
          Your progress is auto-saved in the browser. When you finish, click <b>Download Result JSON</b> and send the downloaded file back.
        </div>
      </div>
      <input id="participantId" placeholder="participant id" />
      <div style="margin-top:14px;">
        <button class="primary" id="startResumeBtn" onclick="startSession()">Start / Resume</button>
      </div>
    </div>

    <div id="mainUI" class="hidden">
      <div class="card">
        <div class="controls">
          <div>
            <div class="progress" id="progressText"></div>
            <div class="prompt" id="verbPrompt"></div>
            <div class="eventText" id="eventText"></div>
          </div>
          <div><span class="pill">Block A</span></div>
        </div>
      </div>

      <div class="card">
        <div class="mediaWrap">
          <button id="prevArrow" class="navArrow left" onclick="prevSample()" title="Previous sample (Left Arrow)">&#8592;</button>
          <img id="gifView" class="media" alt="clip" />
          <button id="nextArrow" class="navArrow right" onclick="nextSample()" title="Next sample (Right Arrow)">&#8594;</button>
        </div>
      </div>

      <div class="card">
        <h3>Does this clip match the action described by the text?</h3>
        <div class="choiceRow" id="containsChoices"></div>
        <div class="hintRow">Shortcuts: <b>1</b>=Yes, <b>2</b>=No, <b>3</b>=Unsure, <b>&larr;</b>=Previous, <b>&rarr;</b>=Next</div>
      </div>

      <div class="card">
        <h3>Optional notes</h3>
        <textarea id="notesBox" placeholder="Anything unclear or notable?"></textarea>
      </div>

      <div class="card">
        <div class="controls">
          <button class="ghost" onclick="reloadGif()">Replay / Restart</button>
          <div class="controls">
            <button class="ghost" onclick="downloadCurrentProgress()">Download Current Progress</button>
          </div>
        </div>
      </div>

      <div class="card footer">
        Your answers are auto-saved in this browser. At the end you should click <b>Download Result JSON</b> and send that file back.
      </div>
    </div>
  </div>

  <script>
    const MANIFEST = __BLOCKA_MANIFEST__;
    if (!MANIFEST || !Array.isArray(MANIFEST.samples)) {
      document.body.innerHTML = '<div style="padding:24px;font-family:Arial">Failed to initialize embedded Block-A manifest</div>';
      throw new Error('Failed to load manifest');
    }

    const SHUFFLE_SEED = 12345;
    let session = null;
    let currentIdx = 0;
    let currentContains = null;
    let memoryStore = {};
    let currentChoiceButtons = [];
    let uiLang = null;
    const UI_LANG_STORAGE_KEY = 'judge_user_study:blockA:ui_lang';
    const LOGIN_I18N = {
      en: {
        banner: 'This is an offline local HTML study page. Your progress is auto-saved in the browser on this computer. When finished, click <b>Download Result JSON</b> and send the downloaded file back.',
        title: 'Block A Annotation',
        subtitle: 'Please enter a participant ID to start or resume.',
        introTitle: 'What this study does',
        introBody: 'In Block A, you will see one motion clip at a time together with a <b>verb</b> and a short <b>event text</b>. Your task is to decide whether the clip matches the described action.',
        howTitle: 'How to answer',
        how1: 'Choose <b>Yes</b> if the clip clearly matches the action described by the text.',
        how2: 'Choose <b>No</b> if it does not match.',
        how3: 'Choose <b>Unsure</b> if you cannot confidently decide.',
        keyTitle: 'Keyboard shortcuts',
        key1: '<b>1</b> = Yes',
        key2: '<b>2</b> = No',
        key3: '<b>3</b> = Unsure',
        key4: '<b>Left / Right</b> = previous / next sample',
        footer: 'Your progress is auto-saved in the browser. When you finish, click <b>Download Result JSON</b> and send the downloaded file back.',
        start: 'Start / Resume',
        placeholder: 'participant id',
      },
      zh: {
        banner: '这是一个离线本地 HTML 测试页面。你的进度会自动保存在当前浏览器中。完成后，请点击 <b>Download Result JSON</b> 下载结果文件并发回。',
        title: 'A 模块标注',
        subtitle: '请输入参与者编号以开始或继续。',
        introTitle: '这个测试在做什么',
        introBody: '在 A 模块中，你会一次看到一个动作片段，以及对应的<b>动词</b>和一段简短的<b>动作文本</b>。你的任务是判断这个动作片段是否符合该文本描述。',
        howTitle: '如何作答',
        how1: '如果动作片段明显符合文本描述，请选择 <b>Yes</b>。',
        how2: '如果不符合，请选择 <b>No</b>。',
        how3: '如果你无法有把握地判断，请选择 <b>Unsure</b>。',
        keyTitle: '键盘快捷键',
        key1: '<b>1</b> = Yes',
        key2: '<b>2</b> = No',
        key3: '<b>3</b> = Unsure',
        key4: '<b>左 / 右方向键</b> = 上一个 / 下一个样例',
        footer: '你的进度会自动保存在浏览器中。完成后，请点击 <b>Download Result JSON</b> 下载结果文件并发回。',
        start: '开始 / 继续',
        placeholder: '参与者编号',
      },
    };

    function showError(message) {
      const box = document.getElementById('errorBox');
      box.textContent = message;
      box.classList.remove('hidden');
    }

    function hideError() {
      const box = document.getElementById('errorBox');
      box.textContent = '';
      box.classList.add('hidden');
    }

    function storageGet(key) {
      try {
        return window.localStorage.getItem(key);
      } catch (err) {
        return Object.prototype.hasOwnProperty.call(memoryStore, key) ? memoryStore[key] : null;
      }
    }

    function storageSet(key, value) {
      try {
        window.localStorage.setItem(key, value);
      } catch (err) {
        memoryStore[key] = value;
      }
    }

    function setInnerHTML(id, html) {
      const el = document.getElementById(id);
      if (el) el.innerHTML = html;
    }

    function setText(id, text) {
      const el = document.getElementById(id);
      if (el) el.textContent = text;
    }

    function applyLoginLanguage() {
      const lang = LOGIN_I18N[uiLang] ? uiLang : 'en';
      const t = LOGIN_I18N[lang];
      setInnerHTML('loginBanner', t.banner);
      setText('loginTitle', t.title);
      setText('loginSubtitle', t.subtitle);
      setText('loginIntroTitle', t.introTitle);
      setInnerHTML('loginIntroBody', t.introBody);
      setText('loginHowTitle', t.howTitle);
      setInnerHTML('loginHow1', t.how1);
      setInnerHTML('loginHow2', t.how2);
      setInnerHTML('loginHow3', t.how3);
      setText('loginKeyTitle', t.keyTitle);
      setInnerHTML('loginKey1', t.key1);
      setInnerHTML('loginKey2', t.key2);
      setInnerHTML('loginKey3', t.key3);
      setInnerHTML('loginKey4', t.key4);
      setInnerHTML('loginFooter', t.footer);
      setText('startResumeBtn', t.start);
      const input = document.getElementById('participantId');
      if (input) input.placeholder = t.placeholder;
      const enBtn = document.getElementById('langEnBtn');
      const zhBtn = document.getElementById('langZhBtn');
      if (enBtn) enBtn.classList.toggle('active', lang === 'en');
      if (zhBtn) zhBtn.classList.toggle('active', lang === 'zh');
    }

    function setUILang(lang) {
      uiLang = LOGIN_I18N[lang] ? lang : 'en';
      storageSet(UI_LANG_STORAGE_KEY, uiLang);
      applyLoginLanguage();
    }

    function storageKey(participantId) {
      const version = (MANIFEST.metadata && MANIFEST.metadata.study_version) || 'blockA_v1';
      return `judge_user_study:${version}:A:${participantId}`;
    }

    function seededShuffle(arr, seedText) {
      let seed = 0;
      for (let i = 0; i < seedText.length; i++) seed = (seed * 131 + seedText.charCodeAt(i)) >>> 0;
      function rand() {
        seed = (1664525 * seed + 1013904223) >>> 0;
        return seed / 4294967296;
      }
      const out = arr.slice();
      for (let i = out.length - 1; i > 0; i--) {
        const j = Math.floor(rand() * (i + 1));
        [out[i], out[j]] = [out[j], out[i]];
      }
      return out;
    }

    function buildChoices() {
      const contains = [
        ['yes','Yes'],
        ['no','No'],
        ['unsure','Unsure'],
      ];
      const containsWrap = document.getElementById('containsChoices');
      containsWrap.innerHTML = '';
      currentChoiceButtons = [];
      contains.forEach(([value,label]) => {
        const btn = document.createElement('button');
        btn.className = 'choice';
        btn.textContent = label;
        btn.dataset.value = value;
        btn.onclick = () => {
          applyChoice(value);
        };
        containsWrap.appendChild(btn);
        currentChoiceButtons.push(btn);
      });
    }

    function applyChoice(value) {
      currentContains = value;
      currentChoiceButtons.forEach(btn => {
        btn.classList.toggle('active', btn.dataset.value === value);
      });
      refreshNavigation();
    }

    function refreshNavigation() {
      const prevBtn = document.getElementById('prevArrow');
      const nextBtn = document.getElementById('nextArrow');
      if (prevBtn) prevBtn.disabled = !session || currentIdx <= 0;
      if (nextBtn) nextBtn.disabled = !session || !currentContains;
    }

    function createOrLoadSession(participantId) {
      const key = storageKey(participantId);
      const existing = storageGet(key);
      if (existing) return JSON.parse(existing);
      const ids = MANIFEST.samples.map(s => s.sample_id);
      const order = seededShuffle(ids, `${participantId}:${SHUFFLE_SEED}`);
      const payload = {
        participant_id: participantId,
        created_at: new Date().toISOString(),
        study_version: (MANIFEST.metadata && MANIFEST.metadata.study_version) || 'blockA_v1',
        order,
        responses: {},
      };
      storageSet(key, JSON.stringify(payload));
      return payload;
    }

    function persistSession() {
      if (!session) return;
      storageSet(storageKey(session.participant_id), JSON.stringify(session));
    }

    function persistCurrentResponse(requireChoice) {
      const sample = currentSample();
      if (!sample) return false;
      const notes = document.getElementById('notesBox').value || '';
      if (requireChoice && !currentContains) {
        showError('Please choose Yes / No / Unsure before moving to the next sample.');
        return false;
      }
      if (currentContains || notes.trim()) {
        session.responses[sample.sample_id] = {
          submitted_at: new Date().toISOString(),
          contains_target_verb: currentContains,
          notes: notes,
        };
        persistSession();
      }
      return true;
    }

    function nextIndexOfSession() {
      const responses = new Set(Object.keys(session.responses || {}));
      for (let i = 0; i < session.order.length; i++) {
        if (!responses.has(session.order[i])) return i;
      }
      return session.order.length;
    }

    function sampleById(sampleId) {
      return MANIFEST.samples.find(s => s.sample_id === sampleId) || null;
    }

    function currentSample() {
      const sampleId = session.order[currentIdx];
      return sampleById(sampleId);
    }

    function startSession() {
      try {
        hideError();
        const participantId = document.getElementById('participantId').value.trim();
        if (!participantId) return;
        session = createOrLoadSession(participantId);
        currentIdx = nextIndexOfSession();
        document.getElementById('loginCard').classList.add('hidden');
        document.getElementById('mainUI').classList.remove('hidden');
        buildChoices();
        renderCurrent();
      } catch (err) {
        showError('Failed to start the study.\\n\\n' + (err && err.message ? err.message : String(err)));
        console.error(err);
      }
    }

    function renderCurrent() {
      const sample = currentSample();
      if (!sample) {
        renderComplete();
        return;
      }
      currentContains = null;
      document.getElementById('notesBox').value = '';
      currentChoiceButtons.forEach(x => x.classList.remove('active'));
      document.getElementById('progressText').textContent = `Sample ${currentIdx + 1} / ${session.order.length}`;
      document.getElementById('verbPrompt').textContent = sample.verb;
      const display = sample.display || {};
      const eventText = (uiLang === 'zh' && display.event_text_zh) ? display.event_text_zh : (display.event_text || '');
      document.getElementById('eventText').textContent = eventText;
      const gifRel = String(sample.media.gif_relpath || '').split('\\\\').join('/');
      const gifUrl = gifRel.startsWith('A/') ? gifRel : ('A/' + gifRel.replace(/^\\.?\\//, ''));
      document.getElementById('gifView').src = gifUrl + '?t=' + Date.now();
      const prev = session.responses[sample.sample_id];
      if (prev) {
        currentContains = prev.contains_target_verb || null;
        document.getElementById('notesBox').value = prev.notes || '';
        if (currentContains) applyChoice(currentContains);
        else refreshNavigation();
      } else {
        refreshNavigation();
      }
    }

    function renderComplete() {
      document.getElementById('mainUI').innerHTML = `
        <div class="card">
          <h1>Completed</h1>
          <p>Your answers are saved in this browser.</p>
          <p>Please click the button below and send the downloaded JSON file back.</p>
          <p><button class="primary" onclick="downloadCurrentProgress()">Download Result JSON</button></p>
        </div>
      `;
    }

    function reloadGif() {
      const sample = currentSample();
      if (!sample) return;
      const gifRel = String(sample.media.gif_relpath || '').split('\\\\').join('/');
      const gifUrl = gifRel.startsWith('A/') ? gifRel : ('A/' + gifRel.replace(/^\\.?\\//, ''));
      document.getElementById('gifView').src = gifUrl + '?t=' + Date.now();
    }

    function prevSample() {
      if (!session || currentIdx <= 0) return;
      hideError();
      persistCurrentResponse(false);
      currentIdx -= 1;
      renderCurrent();
    }

    function nextSample() {
      if (!session) return;
      hideError();
      if (!persistCurrentResponse(true)) return;
      if (currentIdx >= session.order.length - 1) {
        currentIdx = session.order.length;
        renderComplete();
        return;
      }
      currentIdx += 1;
      renderCurrent();
    }

    function downloadCurrentProgress() {
      if (!session) return;
      const payload = JSON.stringify(session, null, 2);
      const blob = new Blob([payload], {type: 'application/json'});
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${session.participant_id}.json`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    }

    document.addEventListener('keydown', (event) => {
      const active = document.activeElement;
      const tag = active && active.tagName ? active.tagName.toLowerCase() : '';
      const isTyping = tag === 'textarea' || tag === 'input';

      if (!session) {
        if (event.key === 'Enter' && tag === 'input') {
          event.preventDefault();
          startSession();
        }
        return;
      }

      if (isTyping && tag === 'textarea') return;

      if (event.key === '1') {
        event.preventDefault();
        applyChoice('yes');
      } else if (event.key === '2') {
        event.preventDefault();
        applyChoice('no');
      } else if (event.key === '3') {
        event.preventDefault();
        applyChoice('unsure');
      } else if (event.key === 'ArrowLeft') {
        event.preventDefault();
        prevSample();
      } else if (event.key === 'ArrowRight') {
        event.preventDefault();
        nextSample();
      }
    });

    uiLang = storageGet(UI_LANG_STORAGE_KEY) || 'en';
    applyLoginLanguage();
  </script>
</body>
</html>
'''


def _load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding='utf-8'))


def _load_a_event_text_zh_map(path: Path | None) -> Dict[str, str]:
    if not path or not path.exists():
        return {}
    out: Dict[str, str] = {}
    with path.open('r', encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            sample_id = (row.get('sample_id') or '').strip()
            text_zh = (row.get('event_text_zh') or '').strip()
            if sample_id and text_zh:
                out[sample_id] = text_zh
    return out


def _apply_a_translations(manifest: Dict[str, Any], event_text_zh_map: Dict[str, str]) -> Dict[str, Any]:
    if not event_text_zh_map:
        return manifest
    data = json.loads(json.dumps(manifest))
    for sample in data.get('samples', []):
        sample_id = sample.get('sample_id', '')
        zh = event_text_zh_map.get(sample_id)
        if zh:
            sample.setdefault('display', {})['event_text_zh'] = zh
    return data


def _write_manifest_js(manifest: Dict[str, Any], out_path: Path) -> None:
    payload = json.dumps(manifest, ensure_ascii=True, separators=(',', ':'))
    out_path.write_text(f"window.BLOCKA_MANIFEST = {payload};\n", encoding='utf-8')


def _write_run_html(manifest: Dict[str, Any], out_path: Path) -> None:
    payload = json.dumps(manifest, ensure_ascii=True, separators=(',', ':'))
    html = HTML_TEMPLATE.replace("__BLOCKA_MANIFEST__", payload)
    out_path.write_text(html, encoding="utf-8")


def build_static_bundle(
    manifest_path: Path,
    bundle_root: Path,
    *,
    copy_media: bool = False,
    translations_event_text_zh: Path | None = None,
) -> None:
    manifest = _load_json(manifest_path)
    manifest = _apply_a_translations(manifest, _load_a_event_text_zh_map(translations_event_text_zh))
    bundle_root.mkdir(parents=True, exist_ok=True)
    a_dir = bundle_root / 'A'
    a_dir.mkdir(parents=True, exist_ok=True)
    (a_dir / 'results').mkdir(parents=True, exist_ok=True)

    # Keep manifest for reference and also emit browser-friendly manifest.js.
    (a_dir / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    _write_manifest_js(manifest, a_dir / 'manifest.js')
    _write_run_html(manifest, bundle_root / 'Run_A.html')

    src_media = manifest_path.parent / 'media'
    dst_media = a_dir / 'media'
    if copy_media:
        if dst_media.exists():
            shutil.rmtree(dst_media)
        shutil.copytree(src_media, dst_media)
    else:
        if dst_media.exists() or dst_media.is_symlink():
            dst_media.unlink() if dst_media.is_symlink() or dst_media.is_file() else shutil.rmtree(dst_media)
        try:
            dst_media.symlink_to(src_media.resolve(), target_is_directory=True)
        except OSError:
            shutil.copytree(src_media, dst_media)

    readme = bundle_root / 'README_STATIC_HTML.md'
    readme.write_text(
        """# Block A Static HTML Bundle\n\n"
        "Open `Run_A.html` directly in a browser. No Python or installation is required for participants.\n\n"
        "## Folder layout\n\n"
        "```text\n"
        "bundle/\n"
        "  Run_A.html\n"
        "  A/\n"
        "    manifest.json\n"
        "    manifest.js\n"
        "    media/\n"
        "    results/\n"
        "```\n\n"
        "## Notes\n\n"
        "- Progress is auto-saved in the browser's local storage on the participant's machine.\n"
        "- At the end, the participant must click **Download Result JSON** and send that file back.\n"
        "- Static HTML cannot silently write files into `A/results/` without browser-specific permissions, so download/export is the portable solution.\n"
        "- `A/results/` remains available if we later switch to a packaged launcher.\n"
        """,
        encoding='utf-8',
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser('Build a static offline HTML bundle for Block A.')
    parser.add_argument('--manifest', type=Path, default=Path('datasets/thesis/user_study/blockA_v1/manifest.json'))
    parser.add_argument('--bundle_root', type=Path, default=Path('datasets/thesis/user_study/user_study_bundle_A_static_preview'))
    parser.add_argument('--copy_media', action='store_true', help='Copy media into bundle instead of symlinking during local preview build.')
    parser.add_argument('--translations_event_text_zh', type=Path, default=Path('datasets/thesis/user_study/translation_materials/blockA_event_texts_v1_zh.csv'))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    build_static_bundle(
        args.manifest,
        args.bundle_root,
        copy_media=bool(args.copy_media),
        translations_event_text_zh=args.translations_event_text_zh,
    )
    print(f'[blockA-static] bundle prepared at: {args.bundle_root}')


if __name__ == '__main__':
    main()

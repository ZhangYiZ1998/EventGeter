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
  <title>Judge User Study - Block BC</title>
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <style>
    body { font-family: Arial, sans-serif; margin: 0; background: #f5f5f7; color: #222; }
    .wrap { max-width: 1320px; margin: 0 auto; padding: 24px; }
    .card { background: white; border-radius: 16px; padding: 20px; box-shadow: 0 6px 24px rgba(0,0,0,0.08); margin-bottom: 18px; }
    .hidden { display: none; }
    .muted { color: #666; }
    .progress { font-size: 14px; color: #555; margin-bottom: 10px; }
    .prompt { font-size: 28px; font-weight: bold; letter-spacing: 0.03em; }
    .subprompt { font-size: 16px; line-height: 1.5; margin-top: 8px; }
    .pairGrid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
    .candCard { background: #fafafa; border-radius: 14px; border: 1px solid #ddd; padding: 14px; }
    .candTitle { font-weight: bold; font-size: 18px; margin-bottom: 10px; }
    img.media { width: 100%; max-height: 520px; object-fit: contain; border-radius: 12px; background: #fff; display:block; }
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
    .partBlock { margin-top: 12px; padding-top: 12px; border-top: 1px solid #ddd; }
    .questionCard { border: 2px solid transparent; transition: border-color 0.12s ease, box-shadow 0.12s ease, background 0.12s ease; }
    .questionCard.activeFocus { border-color: #1f6feb; box-shadow: 0 0 0 4px rgba(31,111,235,0.12); background: #f8fbff; }
    .textDetails { margin-top: 12px; border-top: 1px solid #e5e7eb; padding-top: 10px; }
    .textDetails summary { cursor: pointer; color: #1f4f8f; font-weight: 600; }
    .textDetails summary:hover { color: #14365f; }
    .textDetailsBody { margin-top: 10px; font-size: 14px; line-height: 1.45; color: #374151; }
    .textLabel { font-size: 12px; color: #6b7280; text-transform: uppercase; letter-spacing: 0.04em; margin-bottom: 4px; }
    .textValue { margin-bottom: 10px; white-space: normal; word-break: break-word; }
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
      <h1 id="loginTitle">Block BC Annotation</h1>
      <p class="muted" id="loginSubtitle">Please enter a participant ID to start or resume.</p>
      <div style="margin:16px 0 18px 0; padding:16px; border-radius:12px; background:#f8fafc; border:1px solid #e5e7eb; line-height:1.55;">
        <div id="loginIntroTitle" style="font-weight:700; margin-bottom:8px;">What this study does</div>
        <div id="loginIntroBody" style="margin-bottom:10px;">
          This page contains two related tasks for short motion clips.
        </div>
        <div id="loginBDesc" style="margin-bottom:8px;">
          <b>Block B:</b> compare two clips and choose which one better matches the shown <b>verb</b>.
        </div>
        <div id="loginCDesc" style="margin-bottom:10px;">
          <b>Block C:</b> for trials that also specify a body part, judge whether the clip uses that target body part as the main acting part.
        </div>
        <div id="loginHowTitle" style="font-weight:700; margin-bottom:8px;">How to answer</div>
        <ul style="margin:0 0 10px 20px; padding:0;">
          <li id="loginHow1">First answer the <b>B</b> question: choose Candidate A, Candidate B, or Unsure.</li>
          <li id="loginHow2">If a body-part question appears, answer the <b>C</b> questions for Candidate A and Candidate B separately.</li>
          <li id="loginHow3">If you are unsure how the verb and body part relate, you can expand <b>Show source text</b> under each clip.</li>
        </ul>
        <div id="loginKeyTitle" style="font-weight:700; margin-bottom:8px;">Keyboard shortcuts</div>
        <ul style="margin:0 0 10px 20px; padding:0;">
          <li id="loginKey1"><b>Left / Right</b>: previous / next trial</li>
          <li id="loginKey2"><b>Up / Down</b>: switch the highlighted question box</li>
          <li id="loginKey3"><b>1 / 2 / 3</b>: choose an option for the highlighted question</li>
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
            <div class="subprompt" id="taskHint"></div>
          </div>
          <div><span class="pill">Block BC</span></div>
        </div>
      </div>

      <div class="pairGrid" id="pairGrid"></div>

      <div class="card questionCard" id="pairCard" data-focus-key="pair">
        <h3>Which clip better matches the action?</h3>
        <div class="choiceRow" id="pairChoice"></div>
        <div class="hintRow">Shortcuts: <b>1/2/3</b>=choose option for the highlighted question, <b>&uarr;/&darr;</b>=switch question box, <b>&larr;/&rarr;</b>=previous/next trial.</div>
      </div>

      <div class="card hidden" id="cCard">
        <h3 id="cTitle"></h3>
        <div id="cQuestions"></div>
        <div class="hintRow">When a body-part question is highlighted, <b>1</b>=Yes, <b>2</b>=No, <b>3</b>=Action does not match the verb.</div>
      </div>

      <div class="card">
        <h3>Optional notes</h3>
        <textarea id="notesBox" placeholder="Anything unclear or notable?"></textarea>
      </div>

      <div class="card">
        <div class="controls">
          <div class="controls">
            <button class="ghost" onclick="prevTrial()">Previous</button>
            <button class="ghost" onclick="reloadGifs()">Replay / Restart</button>
          </div>
          <div class="controls">
            <button class="ghost" onclick="downloadCurrentProgress()">Download Current Progress</button>
            <button class="primary" id="submitBtn" onclick="nextTrial()" disabled>Save & Next</button>
          </div>
        </div>
      </div>

      <div class="card footer">
        Your answers are auto-saved in this browser. At the end you should click <b>Download Result JSON</b> and send that file back.
      </div>
    </div>
  </div>

  <script>
    const MANIFEST = __BLOCKBC_MANIFEST__;
    if (!MANIFEST || !Array.isArray(MANIFEST.trials)) {
      document.body.innerHTML = '<div style="padding:24px;font-family:Arial">Failed to initialize embedded Block-BC manifest</div>';
      throw new Error('Failed to load manifest');
    }

    const SHUFFLE_SEED = 12345;
    let session = null;
    let currentIdx = 0;
    let currentPairChoice = null;
    let cAnswers = {};
    let memoryStore = {};
    let currentFocusKey = 'pair';
    let uiLang = null;
    const UI_LANG_STORAGE_KEY = 'judge_user_study:blockBC:ui_lang';
    const LOGIN_I18N = {
      en: {
        banner: 'This is an offline local HTML study page. Your progress is auto-saved in the browser on this computer. When finished, click <b>Download Result JSON</b> and send the downloaded file back.',
        title: 'Block BC Annotation',
        subtitle: 'Please enter a participant ID to start or resume.',
        introTitle: 'What this study does',
        introBody: 'This page contains two related tasks for short motion clips.',
        bDesc: '<b>Block B:</b> compare two clips and choose which one better matches the shown <b>verb</b>.',
        cDesc: '<b>Block C:</b> for trials that also specify a body part, judge whether the clip uses that target body part as the main acting part.',
        howTitle: 'How to answer',
        how1: 'First answer the <b>B</b> question: choose Candidate A, Candidate B, or Unsure.',
        how2: 'If a body-part question appears, answer the <b>C</b> questions for Candidate A and Candidate B separately.',
        how3: 'If you are unsure how the verb and body part relate, you can expand <b>Show source text</b> under each clip.',
        keyTitle: 'Keyboard shortcuts',
        key1: '<b>Left / Right</b>: previous / next trial',
        key2: '<b>Up / Down</b>: switch the highlighted question box',
        key3: '<b>1 / 2 / 3</b>: choose an option for the highlighted question',
        footer: 'Your progress is auto-saved in the browser. When you finish, click <b>Download Result JSON</b> and send the downloaded file back.',
        start: 'Start / Resume',
        placeholder: 'participant id',
      },
      zh: {
        banner: '这是一个离线本地 HTML 测试页面。你的进度会自动保存在当前浏览器中。完成后，请点击 <b>Download Result JSON</b> 下载结果文件并发回。',
        title: 'BC 模块标注',
        subtitle: '请输入参与者编号以开始或继续。',
        introTitle: '这个测试在做什么',
        introBody: '这个页面包含两个相关任务，用来判断短动作片段。',
        bDesc: '<b>B 模块：</b>比较两个动作片段，选择哪一个更符合当前显示的<b>动词</b>。',
        cDesc: '<b>C 模块：</b>对于同时指定了身体部位的试题，判断该动作片段是否由目标身体部位作为主要执行部位。',
        howTitle: '如何作答',
        how1: '先完成 <b>B</b> 问题：在 Candidate A、Candidate B 和 Unsure 中选择一个。',
        how2: '如果出现身体部位问题，再分别回答 Candidate A 和 Candidate B 的 <b>C</b> 问题。',
        how3: '如果你不确定动词和身体部位之间的关系，可以展开每个动作下方的 <b>Show source text</b> 查看对应文本。',
        keyTitle: '键盘快捷键',
        key1: '<b>左 / 右方向键</b>：上一个 / 下一个试题',
        key2: '<b>上 / 下方向键</b>：切换当前高亮的问题框',
        key3: '<b>1 / 2 / 3</b>：为当前高亮的问题选择对应选项',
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
      setInnerHTML('loginBDesc', t.bDesc);
      setInnerHTML('loginCDesc', t.cDesc);
      setText('loginHowTitle', t.howTitle);
      setInnerHTML('loginHow1', t.how1);
      setInnerHTML('loginHow2', t.how2);
      setInnerHTML('loginHow3', t.how3);
      setText('loginKeyTitle', t.keyTitle);
      setInnerHTML('loginKey1', t.key1);
      setInnerHTML('loginKey2', t.key2);
      setInnerHTML('loginKey3', t.key3);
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
      const version = (MANIFEST.metadata && MANIFEST.metadata.study_version) || 'blockBC_v1';
      return `judge_user_study:${version}:BC:${participantId}`;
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

    function presentationOrder(participantId, trialId) {
      let seedText = `${participantId}:${SHUFFLE_SEED}:${trialId}:pair`;
      let seed = 0;
      for (let i = 0; i < seedText.length; i++) seed = (seed * 131 + seedText.charCodeAt(i)) >>> 0;
      seed = (1664525 * seed + 1013904223) >>> 0;
      return (seed / 4294967296) < 0.5 ? [0,1] : [1,0];
    }

    function createOrLoadSession(participantId) {
      const key = storageKey(participantId);
      const existing = storageGet(key);
      if (existing) return JSON.parse(existing);
      const ids = MANIFEST.trials.map(t => t.trial_id);
      const order = seededShuffle(ids, `${participantId}:${SHUFFLE_SEED}`);
      const payload = {
        participant_id: participantId,
        created_at: new Date().toISOString(),
        study_version: (MANIFEST.metadata && MANIFEST.metadata.study_version) || 'blockBC_v1',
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

    function nextIndexOfSession() {
      const responses = new Set(Object.keys(session.responses || {}));
      for (let i = 0; i < session.order.length; i++) {
        if (!responses.has(session.order[i])) return i;
      }
      return session.order.length;
    }

    function trialById(trialId) {
      return MANIFEST.trials.find(t => t.trial_id === trialId) || null;
    }

    function currentTrial() {
      if (!session || currentIdx >= session.order.length) return null;
      return trialById(session.order[currentIdx]);
    }

    function renderTrialForSession(participantId, trial) {
      const order = presentationOrder(participantId, trial.trial_id);
      const presented = [];
      ['A','B'].forEach((slot, i) => {
        const cand = JSON.parse(JSON.stringify(trial.candidates[order[i]]));
        cand.display_slot = slot;
        presented.push(cand);
      });
      const out = JSON.parse(JSON.stringify(trial));
      out.presented_candidates = presented;
      return out;
    }

    function escapeHtml(value) {
      return String(value == null ? '' : value)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/\"/g, '&quot;')
        .replace(/'/g, '&#39;');
    }

    function sourceTextDetails(cand) {
      const localTextValue = (uiLang === 'zh' && cand.local_text_zh) ? cand.local_text_zh : (cand.local_text || '');
      const eventTextLabel = (uiLang === 'zh') ? '动作文本' : 'Event Text';
      const summaryLabel = (uiLang === 'zh') ? '查看文本' : 'Show source text';
      const localText = localTextValue ? `
        <div class="textLabel">${escapeHtml(eventTextLabel)}</div>
        <div class="textValue">${escapeHtml(localTextValue)}</div>
      ` : '';
      if (!localText) return '';
      return `
        <details class="textDetails">
          <summary>${escapeHtml(summaryLabel)}</summary>
          <div class="textDetailsBody">
            ${localText}
          </div>
        </details>
      `;
    }

    function buttonGroup(options, currentValue, onPick, questionKey) {
      const wrap = document.createElement('div');
      wrap.className = 'choiceRow';
      wrap.dataset.questionKey = questionKey || '';
      options.forEach(([value, label]) => {
        const btn = document.createElement('button');
        btn.className = 'choice';
        btn.textContent = label;
        btn.dataset.choiceValue = value;
        if (currentValue === value) btn.classList.add('active');
        btn.onclick = () => {
          [...wrap.children].forEach(x => x.classList.remove('active'));
          btn.classList.add('active');
          onPick(value);
          refreshSubmit();
        };
        wrap.appendChild(btn);
      });
      return wrap;
    }

    function refreshSubmit() {
      const trial = currentTrial();
      const prevBtn = document.getElementById('submitBtn');
      if (!trial || !prevBtn) return;
      let ok = !!currentPairChoice;
      if (trial.c_enabled) {
        ok = ok && ['A','B'].every(slot => ['yes','no'].includes(cAnswers[slot] || ''));
      }
      prevBtn.disabled = !ok;
    }

    function focusOrderForTrial(trial) {
      const order = ['pair'];
      if (trial && trial.c_enabled) {
        order.push('A');
        order.push('B');
      }
      return order;
    }

    function setFocusKey(key) {
      currentFocusKey = key;
      document.querySelectorAll('.questionCard').forEach(el => {
        el.classList.toggle('activeFocus', el.dataset.focusKey === key);
      });
    }

    function moveFocus(delta) {
      const trial = currentTrial();
      if (!trial) return;
      const order = focusOrderForTrial(trial);
      const idx = Math.max(0, order.indexOf(currentFocusKey));
      const nextIdx = Math.min(order.length - 1, Math.max(0, idx + delta));
      setFocusKey(order[nextIdx]);
    }

    function autoAdvanceFocus() {
      const trial = currentTrial();
      if (!trial) return;
      const order = focusOrderForTrial(trial);
      const idx = order.indexOf(currentFocusKey);
      if (idx >= 0 && idx < order.length - 1) {
        setFocusKey(order[idx + 1]);
      } else {
        setFocusKey(order[order.length - 1]);
      }
    }

    function setPairChoice(value, advance=true) {
      currentPairChoice = value;
      const buttons = document.querySelectorAll('#pairChoice button.choice');
      buttons.forEach(btn => btn.classList.toggle('active', btn.dataset.choiceValue === value));
      refreshSubmit();
      if (advance) autoAdvanceFocus();
    }

    function setCChoice(slot, value, advance=true) {
      cAnswers[slot] = value;
      const block = document.querySelector(`#cQuestions .questionCard[data-focus-key="${slot}"]`);
      if (block) {
        const buttons = block.querySelectorAll('button.choice');
        buttons.forEach(btn => btn.classList.toggle('active', btn.dataset.choiceValue === value));
      }
      refreshSubmit();
      if (advance) autoAdvanceFocus();
    }

    function persistCurrentResponse(requireComplete) {
      const trial = currentTrial();
      if (!trial) return false;
      const notes = document.getElementById('notesBox').value || '';
      if (requireComplete) {
        if (!currentPairChoice) {
          showError('Please choose Candidate A, Candidate B, or Unsure before continuing.');
          return false;
        }
        if (trial.c_enabled && !['A','B'].every(slot => ['yes','no','reject'].includes(cAnswers[slot] || ''))) {
          showError('Please answer both body-part questions before continuing.');
          return false;
        }
      }
      if (currentPairChoice || notes.trim() || trial.c_enabled) {
        const presented = renderTrialForSession(session.participant_id, trial).presented_candidates;
        session.responses[trial.trial_id] = {
          submitted_at: new Date().toISOString(),
          preferred_candidate: currentPairChoice,
          preferred_candidate_id: currentPairChoice ? (presented.find(c => c.display_slot === currentPairChoice) || {}).candidate_id || null : null,
          c_enabled: !!trial.c_enabled,
          part_match: trial.c_enabled ? {
            A: { answer: cAnswers['A'] || null, candidate_id: (presented.find(c => c.display_slot === 'A') || {}).candidate_id || null },
            B: { answer: cAnswers['B'] || null, candidate_id: (presented.find(c => c.display_slot === 'B') || {}).candidate_id || null },
          } : null,
          notes: notes,
        };
        persistSession();
      }
      return true;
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
        renderCurrent();
      } catch (err) {
        showError('Failed to start the study.\\n\\n' + (err && err.message ? err.message : String(err)));
        console.error(err);
      }
    }

    function renderCurrent() {
      const trial = currentTrial();
      if (!trial) {
        renderComplete();
        return;
      }
      currentPairChoice = null;
      cAnswers = {};
      document.getElementById('notesBox').value = '';

      const rendered = renderTrialForSession(session.participant_id, trial);
      const prev = session.responses[trial.trial_id] || null;
      if (prev) {
        currentPairChoice = prev.preferred_candidate || null;
        if (prev.part_match) {
          cAnswers['A'] = ((prev.part_match.A || {}).answer) || '';
          cAnswers['B'] = ((prev.part_match.B || {}).answer) || '';
        }
        document.getElementById('notesBox').value = prev.notes || '';
      }

      document.getElementById('progressText').textContent = `Trial ${currentIdx + 1} / ${session.order.length}`;
      document.getElementById('verbPrompt').textContent = rendered.verb;
      document.getElementById('taskHint').textContent = rendered.c_enabled
        ? (uiLang === 'zh'
            ? `先选择哪个动作片段更符合该动词。然后判断每个片段是否符合目标身体部位：${rendered.c_prompt.target_phrase}。`
            : `First choose which clip better matches the verb. Then judge whether each clip matches the target body part: ${rendered.c_prompt.target_phrase}.`)
        : (uiLang === 'zh'
            ? '请选择哪个动作片段更符合该动词。'
            : 'Choose which clip better matches the verb.');

      const pairGrid = document.getElementById('pairGrid');
      pairGrid.innerHTML = '';
      rendered.presented_candidates.forEach((cand) => {
        const card = document.createElement('div');
        card.className = 'card candCard';
        const gifRelRaw = String((cand.media || {}).gif_relpath || '');
        const gifRel = gifRelRaw.split('\\\\').join('/');
        const gifUrl = gifRel.startsWith('BC/') ? gifRel : ('BC/' + gifRel.replace(/^\\.?\\//, ''));
        card.innerHTML = `
          <div class="candTitle">Candidate ${cand.display_slot}</div>
          <img class="media" id="gif_${cand.display_slot}" src="${gifUrl}?t=${Date.now()}" alt="candidate ${cand.display_slot}" />
          ${sourceTextDetails(cand)}
        `;
        pairGrid.appendChild(card);
      });

      const pairChoiceWrap = document.getElementById('pairChoice');
      pairChoiceWrap.innerHTML = '';
      pairChoiceWrap.appendChild(buttonGroup([
        ['A', 'Candidate A'],
        ['B', 'Candidate B'],
        ['unsure', 'Unsure']
      ], currentPairChoice, (v) => { currentPairChoice = v; }, 'pair'));

      const cCard = document.getElementById('cCard');
      if (rendered.c_enabled) {
        cCard.classList.remove('hidden');
        document.getElementById('cTitle').textContent = (uiLang === 'zh')
          ? `每个动作片段是否使用了目标身体部位：${rendered.c_prompt.target_phrase}？`
          : `Does each clip use the target body part: ${rendered.c_prompt.target_phrase}?`;
        const cQuestions = document.getElementById('cQuestions');
        cQuestions.innerHTML = '';
        rendered.presented_candidates.forEach((cand) => {
          const block = document.createElement('div');
          block.className = 'partBlock questionCard';
          block.dataset.focusKey = cand.display_slot;
          const label = document.createElement('div');
          label.textContent = `Candidate ${cand.display_slot}`;
          label.style.fontWeight = 'bold';
          label.style.marginBottom = '8px';
          block.appendChild(label);
          block.appendChild(buttonGroup([
            ['yes', 'Yes'],
            ['no', 'No'],
            ['reject', 'Action does not match verb']
          ], cAnswers[cand.display_slot] || '', (v) => { cAnswers[cand.display_slot] = v; }, cand.display_slot));
          cQuestions.appendChild(block);
        });
      } else {
        cCard.classList.add('hidden');
      }
      const pairCard = document.getElementById('pairCard');
      if (pairCard) pairCard.dataset.focusKey = 'pair';
      if (!currentPairChoice) setFocusKey('pair');
      else if (rendered.c_enabled && !cAnswers['A']) setFocusKey('A');
      else if (rendered.c_enabled && !cAnswers['B']) setFocusKey('B');
      else setFocusKey(rendered.c_enabled ? 'B' : 'pair');
      refreshSubmit();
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

    function prevTrial() {
      if (!session || currentIdx <= 0) return;
      hideError();
      persistCurrentResponse(false);
      currentIdx -= 1;
      renderCurrent();
    }

    function nextTrial() {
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

    function reloadGifs() {
      const trial = currentTrial();
      if (!trial) return;
      const rendered = renderTrialForSession(session.participant_id, trial);
      rendered.presented_candidates.forEach((cand) => {
        const gifRelRaw = String((cand.media || {}).gif_relpath || '');
        const gifRel = gifRelRaw.split('\\\\').join('/');
        const gifUrl = gifRel.startsWith('BC/') ? gifRel : ('BC/' + gifRel.replace(/^\\.?\\//, ''));
        const img = document.getElementById(`gif_${cand.display_slot}`);
        if (img) img.src = gifUrl + '?t=' + Date.now();
      });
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
        if (currentFocusKey === 'pair') setPairChoice('A');
        else setCChoice(currentFocusKey, 'yes');
      } else if (event.key === '2') {
        event.preventDefault();
        if (currentFocusKey === 'pair') setPairChoice('B');
        else setCChoice(currentFocusKey, 'no');
      } else if (event.key === '3') {
        event.preventDefault();
        if (currentFocusKey === 'pair') setPairChoice('unsure');
        else setCChoice(currentFocusKey, 'reject');
      } else if (event.key === 'ArrowUp') {
        event.preventDefault();
        moveFocus(-1);
      } else if (event.key === 'ArrowDown') {
        event.preventDefault();
        moveFocus(1);
      } else if (event.key === 'ArrowLeft') {
        event.preventDefault();
        prevTrial();
      } else if (event.key === 'ArrowRight') {
        event.preventDefault();
        nextTrial();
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


def _load_bc_local_text_zh_map(path: Path | None) -> Dict[str, str]:
    if not path or not path.exists():
        return {}
    out: Dict[str, str] = {}
    with path.open('r', encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            event_key = (row.get('event_key') or '').strip()
            text_zh = (row.get('local_text_zh') or '').strip()
            if event_key and text_zh:
                out[event_key] = text_zh
    return out


def _apply_bc_translations(manifest: Dict[str, Any], local_text_zh_map: Dict[str, str]) -> Dict[str, Any]:
    if not local_text_zh_map:
        return manifest
    data = json.loads(json.dumps(manifest))
    for trial in data.get('trials', []):
        for cand in trial.get('candidates', []):
            event_key = cand.get('event_key', '')
            zh = local_text_zh_map.get(event_key)
            if zh:
                cand['local_text_zh'] = zh
    return data


def _write_manifest_js(manifest: Dict[str, Any], out_path: Path) -> None:
    payload = json.dumps(manifest, ensure_ascii=True, separators=(',', ':'))
    out_path.write_text(f"window.BLOCKBC_MANIFEST = {payload};\n", encoding='utf-8')


def _write_run_html(manifest: Dict[str, Any], out_path: Path) -> None:
    payload = json.dumps(manifest, ensure_ascii=True, separators=(',', ':'))
    html = HTML_TEMPLATE.replace("__BLOCKBC_MANIFEST__", payload)
    out_path.write_text(html, encoding='utf-8')


def build_static_bundle(
    manifest_path: Path,
    bundle_root: Path,
    *,
    copy_media: bool = False,
    translations_local_text_zh: Path | None = None,
) -> None:
    manifest = _load_json(manifest_path)
    manifest = _apply_bc_translations(manifest, _load_bc_local_text_zh_map(translations_local_text_zh))
    bundle_root.mkdir(parents=True, exist_ok=True)
    bc_dir = bundle_root / 'BC'
    bc_dir.mkdir(parents=True, exist_ok=True)
    (bc_dir / 'results').mkdir(parents=True, exist_ok=True)

    (bc_dir / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    _write_manifest_js(manifest, bc_dir / 'manifest.js')
    _write_run_html(manifest, bundle_root / 'Run_BC.html')

    src_media = manifest_path.parent / 'media'
    dst_media = bc_dir / 'media'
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
        """# Block BC Static HTML Bundle\n\n"
        "Open `Run_BC.html` directly in a browser. No Python or installation is required for participants.\n\n"
        "## Folder layout\n\n"
        "```text\n"
        "bundle/\n"
        "  Run_BC.html\n"
        "  BC/\n"
        "    manifest.json\n"
        "    manifest.js\n"
        "    media/\n"
        "    results/\n"
        "```\n\n"
        "## Notes\n\n"
        "- Progress is auto-saved in the browser's local storage on the participant's machine.\n"
        "- At the end, the participant must click **Download Result JSON** and send that file back.\n"
        "- Static HTML cannot silently write files into `BC/results/` without browser-specific permissions, so download/export is the portable solution.\n"
        "- `BC/results/` remains available if we later switch to a packaged launcher.\n"
        """,
        encoding='utf-8',
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser('Build a static offline HTML bundle for Block BC.')
    parser.add_argument('--manifest', type=Path, default=Path('datasets/thesis/user_study/blockBC_v1/manifest.json'))
    parser.add_argument('--bundle_root', type=Path, default=Path('datasets/thesis/user_study/user_study_bundle_BC_static_preview'))
    parser.add_argument('--copy_media', action='store_true', help='Copy media into bundle instead of symlinking during local preview build.')
    parser.add_argument('--translations_local_text_zh', type=Path, default=Path('datasets/thesis/user_study/translation_materials/blockBC_event_texts_v1_zh.csv'))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    build_static_bundle(
        args.manifest,
        args.bundle_root,
        copy_media=bool(args.copy_media),
        translations_local_text_zh=args.translations_local_text_zh,
    )
    print(f'[blockBC-static] bundle prepared at: {args.bundle_root}')


if __name__ == '__main__':
    main()

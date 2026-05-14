const APP_VERSION = "frontend-20260314-2";
const MAX_FILE_SIZE_BYTES = 15 * 1024 * 1024;
const DEFAULT_PROVIDER = "gemini";
const DEFAULT_MODEL = "gemini-3-flash-preview";
const isEn = document.documentElement.lang.toLowerCase().startsWith("en");

const METRIC_ZH_MAP = {
  "Keyword Alignment": "关键词匹配",
  "Project Relevance": "项目相关度",
  "Business Impact Expression": "业务价值表达",
  "Core Technical Depth": "核心技术深度",
  "System Design & Architecture": "系统设计与架构",
  "Delivery & Execution": "交付与执行",
  "Domain/Business Alignment": "业务领域匹配",
  "Tooling & Engineering Excellence": "工程化能力",
  "Leadership & Collaboration": "协作与影响力",
};

const I18N = isEn
  ? {
      waiting: "Waiting",
      running: "In progress",
      done: "Completed",
      retry: "Retry",
      hintLoaded: "Page loaded ({version}), checking service availability...",
      hintDefault: "Click start when ready. JobWinner handles the pipeline.",
      hintFileReady: "Resume file loaded.",
      hintManualReady: "Manual resume text detected.",
      hintSubmitted: "Request sent. Workflow started.",
      hintDone: "Generation complete. You can save PDF now.",
      hintServiceMissing: "Core AI service is not configured in backend .env.",
      hintProviderFetchFailed: "Provider status is unavailable. Please retry.",
      hintCodeNoPermission: "This account has no permission to generate project code files yet.",
      hintPdf: "Print dialog opened. Choose 'Save as PDF'.",
      generateIdle: "Start Generation",
      generateRunning: "Generating...",
      generateSetup: "Waiting for service setup",
      progressTitle: "Generation Progress",
      progressTipRunning: "Workflow is running. Click the bar to collapse or expand.",
      progressTipDone: "All steps completed. Please review your results below.",
      progressMiniIdle: "Waiting",
      scoreFallback: "No structured scores were returned this time. Please retry once.",
      scoreInsightFallback: "No additional insight for this metric.",
      projectFallbackTitle: "No project cards returned",
      projectFallbackBody: "The model did not return structured project cards. Retry to refresh.",
      steps: [
        { label: "Parsing resume content", eta: "~10s" },
        { label: "Parsing target job description", eta: "~8s" },
        { label: "Building fit-score profile", eta: "~15s" },
        { label: "Designing upgrade projects", eta: "~18s" },
        { label: "Generating final resume", eta: "~20s" },
      ],
      errNetwork: "Network hiccup. Please try again.",
      errTimeout: "Request timed out. Please retry.",
      errFileRequired: "Please upload your resume file or enter resume text manually.",
      errFileType: "Only PDF or DOCX files are supported.",
      errFileSize: "Please keep file size under 15MB.",
      errResumeManualShort: "Manual resume text is too short. Please provide more details.",
      errPdfShort: "Parsed PDF text is too short. Please upload a selectable-text PDF.",
      errDocxShort: "DOCX text is too short. Please check file content.",
      errDocxLoader: "DOCX parser failed to load. Please retry.",
      errJdRequired: "Please paste a job URL or full JD text.",
      errJdShort: "JD text is too short. Please provide a complete description.",
      errJdUrlShort: "JD extracted from URL is too short. Please paste full JD text.",
      fileReadyPrefix: "Ready",
      unknownScoreMetric: "Score",
      unknownProjectTitle: "Project",
      projectTechTitle: "Technical focus",
      projectToolingTitle: "Tooling notes",
      projectOutcomeTitle: "Expected result",
      rolePrefix: "Role:",
      keywordPrefix: "Keyword:",
    }
  : {
      waiting: "等待中",
      running: "进行中",
      done: "已完成",
      retry: "重试",
      hintLoaded: "页面已加载（{version}），正在检查服务可用性...",
      hintDefault: "准备好后点击开始，JobWinner 会自动执行全流程。",
      hintFileReady: "简历文件已加载。",
      hintManualReady: "已检测到手动输入的履历内容。",
      hintSubmitted: "请求已提交，工作流已启动。",
      hintDone: "生成完成，你可以保存 PDF。",
      hintServiceMissing: "后端核心 AI 服务未配置，暂不可执行。",
      hintProviderFetchFailed: "模型状态获取失败，请稍后重试。",
      hintCodeNoPermission: "当前账号暂无项目代码文件自动生成权限。",
      hintPdf: "已打开打印面板，请选择“另存为 PDF”。",
      generateIdle: "开始智能生成",
      generateRunning: "正在生成...",
      generateSetup: "等待服务配置",
      progressTitle: "生成进度",
      progressTipRunning: "工作流执行中，点击进度条可收起或展开。",
      progressTipDone: "全部步骤已完成，请在下方查看结果。",
      progressMiniIdle: "等待中",
      scoreFallback: "本次未返回结构化评分，请重试一次。",
      scoreInsightFallback: "该维度暂未返回详细说明。",
      projectFallbackTitle: "本次未返回项目卡片",
      projectFallbackBody: "模型本次未返回结构化项目卡片，建议重试刷新。",
      steps: [
        { label: "解析履历内容", eta: "约 10 秒" },
        { label: "解析目标岗位信息", eta: "约 8 秒" },
        { label: "构建岗位匹配画像", eta: "约 15 秒" },
        { label: "规划背景补强项目", eta: "约 18 秒" },
        { label: "生成最终简历版本", eta: "约 20 秒" },
      ],
      errNetwork: "网络开小差了，请重试。",
      errTimeout: "请求超时，请重试。",
      errFileRequired: "请上传简历文件或直接输入履历内容。",
      errFileType: "仅支持 PDF 或 DOCX 文件。",
      errFileSize: "文件大小请控制在 15MB 以内。",
      errResumeManualShort: "手动输入的履历内容过短，请补充更多信息。",
      errPdfShort: "PDF 解析文本过短，请上传可复制文本的 PDF。",
      errDocxShort: "DOCX 解析文本过短，请检查文件内容。",
      errDocxLoader: "DOCX 解析组件加载失败，请重试。",
      errJdRequired: "请粘贴岗位 URL 或完整 JD 文本。",
      errJdShort: "JD 文本过短，请补充完整。",
      errJdUrlShort: "URL 提取出的 JD 过短，请改为粘贴完整 JD 文本。",
      fileReadyPrefix: "已就绪",
      unknownScoreMetric: "评分",
      unknownProjectTitle: "项目",
      projectTechTitle: "技术细节",
      projectToolingTitle: "工具与工程化",
      projectOutcomeTitle: "预期结果",
      rolePrefix: "岗位：",
      keywordPrefix: "关键词：",
    };

const state = {
  resumeMode: "file",
  resumeFile: null,
  isSubmitting: false,
  mammothLoader: null,
  workflowTimer: null,
  workflowIdx: 2,
};

const refs = {
  generatorCard: document.getElementById("generatorCard"),
  resumeModeFileBtn: document.getElementById("resumeModeFileBtn"),
  resumeModeManualBtn: document.getElementById("resumeModeManualBtn"),
  resumeFileMode: document.getElementById("resumeFileMode"),
  resumeManualMode: document.getElementById("resumeManualMode"),
  resumeManualInput: document.getElementById("resumeManualInput"),
  resumeDropzone: document.getElementById("resumeDropzone"),
  resumeFileInput: document.getElementById("resumeFileInput"),
  fileStatus: document.getElementById("fileStatus"),
  jdInput: document.getElementById("jdInput"),
  formHint: document.getElementById("formHint"),
  generateBtn: document.getElementById("generateBtn"),
  progressCard: document.getElementById("progressCard"),
  progressBarToggle: document.getElementById("progressBarToggle"),
  progressBarTitle: document.getElementById("progressBarTitle"),
  progressMiniState: document.getElementById("progressMiniState"),
  progressList: document.getElementById("progressList"),
  progressTip: document.getElementById("progressTip"),
  resultsSection: document.getElementById("resultsSection"),
  scoreTitle: document.getElementById("scoreTitle"),
  scoreGrid: document.getElementById("scoreGrid"),
  gapSummaryOutput: document.getElementById("gapSummaryOutput"),
  roleTagCloud: document.getElementById("roleTagCloud"),
  projectCardsGrid: document.getElementById("projectCardsGrid"),
  codeGenHint: document.getElementById("codeGenHint"),
  generateCodeBtn: document.getElementById("generateCodeBtn"),
  savePdfBtn: document.getElementById("savePdfBtn"),
  finalResumeFrame: document.getElementById("finalResumeFrame"),
  finalResumeText: document.getElementById("finalResumeText"),
};

const progressItems = [];
const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function fmt(template, vars = {}) {
  return String(template || "").replace(/\{(\w+)\}/g, (_m, k) => vars[k] ?? "");
}

function sleep(ms) {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}

function setFormHint(text, kind = "muted") {
  refs.formHint.textContent = text;
  refs.formHint.classList.toggle("is-error", kind === "error");
}

function setSubmitting(submitting) {
  state.isSubmitting = submitting;
  refs.generateBtn.disabled = submitting;
  refs.generateBtn.textContent = submitting ? I18N.generateRunning : I18N.generateIdle;
}

function showProgressCard() {
  refs.progressCard.hidden = false;
  refs.progressCard.classList.add("is-visible");
  refs.progressCard.classList.remove("is-collapsed");
  refs.progressBarToggle.setAttribute("aria-expanded", "true");
}

function toggleProgressCardCollapsed() {
  if (refs.progressCard.hidden) return;
  const collapsed = refs.progressCard.classList.toggle("is-collapsed");
  refs.progressBarToggle.setAttribute("aria-expanded", collapsed ? "false" : "true");
}

function isLikelyUrl(input) {
  const text = String(input || "").trim();
  if (!text || /\s/.test(text)) return false;
  try {
    const url = new URL(text);
    return url.protocol === "http:" || url.protocol === "https:";
  } catch (_err) {
    return false;
  }
}

function normalizeError(error) {
  if (!error) return I18N.errNetwork;
  if (error.name === "AbortError") return I18N.errTimeout;
  const message = String(error.message || "").trim();
  if (!message) return I18N.errNetwork;
  if (message.includes("Failed to fetch") || message.includes("NetworkError")) return I18N.errNetwork;
  if (error.status >= 500) return I18N.errNetwork;
  return message;
}

async function fetchJsonWithRetry(url, options = {}, config = {}) {
  const timeoutMs = config.timeoutMs ?? 30000;
  const retries = config.retries ?? 1;
  const retryDelayMs = config.retryDelayMs ?? 900;
  let lastError = null;

  for (let attempt = 0; attempt <= retries; attempt += 1) {
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), timeoutMs);
    try {
      const response = await fetch(url, { ...options, signal: controller.signal });
      const text = await response.text();
      let data = {};
      try {
        data = text ? JSON.parse(text) : {};
      } catch (_err) {
        data = { detail: text };
      }

      if (!response.ok) {
        const err = new Error(data?.detail || `Request failed (${response.status})`);
        err.status = response.status;
        err.isHttp = true;
        throw err;
      }
      return data;
    } catch (error) {
      lastError = error;
      const retryable = error.name === "AbortError" || !error.isHttp || error.status >= 500;
      if (attempt < retries && retryable) {
        await sleep(retryDelayMs * (attempt + 1));
        continue;
      }
      break;
    } finally {
      window.clearTimeout(timer);
    }
  }

  throw lastError || new Error(I18N.errNetwork);
}

function isModelNotFoundError(error) {
  const message = String(error?.message || "").toLowerCase();
  return message.includes("model") && (message.includes("not found") || message.includes("not supported"));
}

function setResumeMode(mode) {
  state.resumeMode = mode;
  const useFile = mode === "file";
  refs.resumeModeFileBtn.classList.toggle("is-active", useFile);
  refs.resumeModeManualBtn.classList.toggle("is-active", !useFile);
  refs.resumeFileMode.hidden = !useFile;
  refs.resumeManualMode.hidden = useFile;
}

function validateResumeFile(file) {
  if (!file) throw new Error(I18N.errFileRequired);
  const name = String(file.name || "").toLowerCase();
  if (!(name.endsWith(".pdf") || name.endsWith(".docx"))) throw new Error(I18N.errFileType);
  if (file.size > MAX_FILE_SIZE_BYTES) throw new Error(I18N.errFileSize);
}

async function ensureMammothLoaded() {
  if (window.mammoth) return;
  if (state.mammothLoader) return state.mammothLoader;
  state.mammothLoader = new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = "https://cdn.jsdelivr.net/npm/mammoth@1.8.0/mammoth.browser.min.js";
    script.async = true;
    script.onload = resolve;
    script.onerror = () => reject(new Error(I18N.errDocxLoader));
    document.head.appendChild(script);
  });
  return state.mammothLoader;
}

async function extractResumeTextFromFile(file) {
  const name = String(file.name || "").toLowerCase();
  if (name.endsWith(".pdf")) {
    const fd = new FormData();
    fd.append("file", file);
    const data = await fetchJsonWithRetry("/api/extract-pdf-text", { method: "POST", body: fd }, { timeoutMs: 120000, retries: 1 });
    const text = String(data?.text || "").trim();
    if (text.length < 20) throw new Error(I18N.errPdfShort);
    return text;
  }

  if (name.endsWith(".docx")) {
    await ensureMammothLoaded();
    const result = await window.mammoth.extractRawText({ arrayBuffer: await file.arrayBuffer() });
    const text = String(result?.value || "").trim();
    if (text.length < 20) throw new Error(I18N.errDocxShort);
    return text;
  }

  throw new Error(I18N.errFileType);
}

async function resolveResumeText() {
  const manualText = String(refs.resumeManualInput.value || "").trim();
  if (state.resumeMode === "manual") {
    if (manualText.length < 20) throw new Error(I18N.errResumeManualShort);
    return manualText;
  }

  if (manualText.length >= 20) {
    return manualText;
  }

  validateResumeFile(state.resumeFile);
  return extractResumeTextFromFile(state.resumeFile);
}

async function resolveJobDescription(input) {
  const text = String(input || "").trim();
  if (text.length < 10) throw new Error(I18N.errJdRequired);

  if (!isLikelyUrl(text)) {
    if (text.length < 20) throw new Error(I18N.errJdShort);
    return { jobDescription: text };
  }

  const data = await fetchJsonWithRetry(
    "/api/extract-jd-from-url",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: text, providers: [DEFAULT_PROVIDER] }),
    },
    { timeoutMs: 120000, retries: 1 },
  );

  const jdText = String(data?.text || "").trim();
  if (jdText.length < 20) throw new Error(I18N.errJdUrlShort);
  return { jobDescription: jdText };
}

function metricLabel(metric) {
  const raw = String(metric || "").trim();
  if (!raw) return I18N.unknownScoreMetric;
  if (isEn) return raw;
  return METRIC_ZH_MAP[raw] || raw;
}

function deriveKeywordTagsFromText(text) {
  const content = String(text || "");
  if (!content) return [];

  if (isEn) {
    const stop = new Set(["with", "from", "that", "this", "and", "the", "for", "you", "your", "will", "have", "role", "team", "years"]);
    const words = content
      .toLowerCase()
      .split(/[^a-z0-9+#.]+/)
      .filter((w) => w.length >= 4 && w.length <= 24 && !stop.has(w));
    return Array.from(new Set(words)).slice(0, 6);
  }

  const matches = content.match(/[\u4e00-\u9fa5]{2,8}/g) || [];
  return Array.from(new Set(matches)).slice(0, 6);
}

function renderRoleTags(data, jdText) {
  refs.roleTagCloud.innerHTML = "";

  const roleTags = Array.isArray(data?.suggested_roles)
    ? data.suggested_roles.slice(0, 3).map((role) => `${I18N.rolePrefix} ${role}`)
    : [];
  const keywordPayload = Array.isArray(data?.job_keywords) ? data.job_keywords.slice(0, 6) : [];
  const fallbackKeywords = keywordPayload.length ? [] : deriveKeywordTagsFromText(jdText);
  const keywordTags = [...keywordPayload, ...fallbackKeywords].slice(0, 6).map((kw) => `${I18N.keywordPrefix} ${kw}`);

  [...roleTags, ...keywordTags].slice(0, 8).forEach((tag) => {
    const node = document.createElement("span");
    node.textContent = tag;
    refs.roleTagCloud.appendChild(node);
  });
}

function initProgressList() {
  refs.progressList.innerHTML = "";
  progressItems.length = 0;

  I18N.steps.forEach((step, idx) => {
    const li = document.createElement("li");
    li.dataset.idx = String(idx);
    li.innerHTML = `
      <span class="status-dot"></span>
      <div class="step-meta">
        <span class="step-text">${step.label}</span>
        <span class="step-eta">${step.eta}</span>
      </div>
      <span class="step-state">${I18N.waiting}</span>
    `;
    refs.progressList.appendChild(li);
    progressItems.push(li);
  });
  refs.progressMiniState.textContent = I18N.progressMiniIdle;
}

function setProgressStatus(index, status) {
  const item = progressItems[index];
  if (!item) return;

  item.classList.remove("is-running", "is-done", "is-error");
  if (status === "running") item.classList.add("is-running");
  if (status === "done") item.classList.add("is-done");
  if (status === "error") item.classList.add("is-error");

  const stateEl = item.querySelector(".step-state");
  if (stateEl) {
    stateEl.textContent =
      status === "running"
        ? I18N.running
        : status === "done"
          ? I18N.done
          : status === "error"
            ? I18N.retry
            : I18N.waiting;
  }

  if (status === "running") {
    const text = item.querySelector(".step-text")?.textContent || I18N.progressMiniIdle;
    refs.progressMiniState.textContent = `${text} · ${I18N.running}`;
  }
}

function startWorkflowSimulation() {
  stopWorkflowSimulation();
  state.workflowIdx = 2;
  setProgressStatus(state.workflowIdx, "running");

  state.workflowTimer = window.setInterval(() => {
    if (!state.isSubmitting) return;
    if (state.workflowIdx >= I18N.steps.length - 1) return;
    setProgressStatus(state.workflowIdx, "done");
    state.workflowIdx += 1;
    setProgressStatus(state.workflowIdx, "running");
  }, 12000);
}

function stopWorkflowSimulation() {
  if (!state.workflowTimer) return;
  window.clearInterval(state.workflowTimer);
  state.workflowTimer = null;
}

function renderScores(scores) {
  refs.scoreGrid.innerHTML = "";
  if (!Array.isArray(scores) || !scores.length) {
    refs.scoreGrid.innerHTML = `
      <div class="score-card">
        <h4>${I18N.scoreFallback}</h4>
        <p class="score-note">${I18N.scoreInsightFallback}</p>
      </div>
    `;
    return;
  }

  scores.slice(0, 3).forEach((item) => {
    const score = Math.max(0, Math.min(100, Number(item.score) || 0));
    const card = document.createElement("div");
    card.className = "score-card";
    card.innerHTML = `
      <h4>${metricLabel(item.metric)}</h4>
      <div class="score-dial" style="--p:${score}" data-score="${score}"></div>
      <p class="score-note">${String(item.insight || "").trim() || I18N.scoreInsightFallback}</p>
    `;
    refs.scoreGrid.appendChild(card);
  });
}

function renderProjectCards(cards) {
  refs.projectCardsGrid.innerHTML = "";
  if (!Array.isArray(cards) || !cards.length) {
    refs.projectCardsGrid.innerHTML = `
      <div class="project-card">
        <h4>${I18N.projectFallbackTitle}</h4>
        <p>${I18N.projectFallbackBody}</p>
      </div>
    `;
    return;
  }

  cards.slice(0, 3).forEach((item) => {
    const title = String(item.title || "").trim() || I18N.unknownProjectTitle;
    const summary = String(item.summary || "").trim();
    const outcome = String(item.expected_outcome || "").trim();
    const stackList = Array.isArray(item.tech_stack) ? item.tech_stack : [];
    const technicalDetails = Array.isArray(item.technical_details) ? item.technical_details : [];
    const toolingNotes = String(item.tooling_notes || "").trim();
    const detailList = technicalDetails
      .filter((line) => String(line || "").trim())
      .slice(0, 4)
      .map((line) => `<p class="project-meta-text">- ${line}</p>`)
      .join("");

    const card = document.createElement("div");
    card.className = "project-card";
    card.innerHTML = `
      <h4>${title}</h4>
      <div class="chip-row">${stackList.slice(0, 6).map((x) => `<span>${x}</span>`).join("")}</div>
      <p>${summary}</p>
      <p class="project-meta-title">${I18N.projectTechTitle}</p>
      ${detailList || `<p class="project-meta-text">${summary || "-"}</p>`}
      <p class="project-meta-title">${I18N.projectToolingTitle}</p>
      <p class="project-meta-text">${toolingNotes || "-"}</p>
      <p class="project-meta-title">${I18N.projectOutcomeTitle}</p>
      <p class="project-meta-text">${outcome || "-"}</p>
    `;
    refs.projectCardsGrid.appendChild(card);
  });
}

function renderResults(data, jdText) {
  renderScores(data.match_scores || []);
  refs.gapSummaryOutput.textContent = String(data.gap_summary || "").trim() || I18N.scoreFallback;
  renderRoleTags(data, jdText);
  renderProjectCards(data.featured_projects || []);

  refs.finalResumeFrame.srcdoc = data.final_resume_html || "";
  refs.finalResumeText.textContent = data.final_resume_text || "";

  refs.resultsSection.hidden = false;
  refs.resultsSection.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
}

async function onGenerate() {
  if (state.isSubmitting) return;

  try {
    setSubmitting(true);
    setFormHint(I18N.hintSubmitted, "muted");
    refs.generatorCard.classList.add("is-hidden");
    refs.resultsSection.hidden = true;

    initProgressList();
    showProgressCard();
    refs.progressBarTitle.textContent = I18N.progressTitle;
    refs.progressTip.textContent = I18N.progressTipRunning;

    setProgressStatus(0, "running");
    const resumeText = await resolveResumeText();
    setProgressStatus(0, "done");

    setProgressStatus(1, "running");
    const jdInfo = await resolveJobDescription(refs.jdInput.value);
    setProgressStatus(1, "done");

    startWorkflowSimulation();

    const buildPayload = (modelOverride) => ({
      resume_text: resumeText,
      job_description: jdInfo.jobDescription,
      html_template_resume: null,
      provider: DEFAULT_PROVIDER,
      providers: [DEFAULT_PROVIDER],
      model_override: modelOverride,
      output_language: isEn ? "en" : "zh",
    });

    let data;
    try {
      data = await fetchJsonWithRetry(
        "/api/run-workflow",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(buildPayload(DEFAULT_MODEL)),
        },
        { timeoutMs: 360000, retries: 1, retryDelayMs: 1200 },
      );
    } catch (firstError) {
      if (!isModelNotFoundError(firstError)) {
        throw firstError;
      }
      data = await fetchJsonWithRetry(
        "/api/run-workflow",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(buildPayload(null)),
        },
        { timeoutMs: 360000, retries: 0 },
      );
    }

    stopWorkflowSimulation();
    for (let idx = 2; idx < I18N.steps.length; idx += 1) {
      setProgressStatus(idx, "done");
      // eslint-disable-next-line no-await-in-loop
      await sleep(110);
    }

    refs.progressMiniState.textContent = I18N.done;
    refs.progressTip.textContent = I18N.progressTipDone;
    renderResults(data, jdInfo.jobDescription);
    setFormHint(I18N.hintDone, "muted");
  } catch (error) {
    stopWorkflowSimulation();
    const message = normalizeError(error);
    const activeIdx = progressItems.findIndex((item) => item.classList.contains("is-running"));
    if (activeIdx >= 0) {
      setProgressStatus(activeIdx, "error");
    }
    refs.progressMiniState.textContent = I18N.retry;
    refs.progressTip.textContent = message;
    setFormHint(message, "error");
  } finally {
    refs.generatorCard.classList.remove("is-hidden");
    setSubmitting(false);
  }
}

async function loadServiceStatus() {
  try {
    const list = await fetchJsonWithRetry("/api/providers", {}, { timeoutMs: 15000, retries: 1 });
    const provider = Array.isArray(list) ? list.find((item) => item.provider === DEFAULT_PROVIDER) : null;
    if (!provider?.configured) {
      refs.generateBtn.disabled = true;
      refs.generateBtn.textContent = I18N.generateSetup;
      setFormHint(I18N.hintServiceMissing, "error");
      return;
    }

    refs.generateBtn.disabled = false;
    refs.generateBtn.textContent = I18N.generateIdle;
    setFormHint(I18N.hintDefault, "muted");
  } catch (_err) {
    refs.generateBtn.disabled = true;
    refs.generateBtn.textContent = I18N.generateSetup;
    setFormHint(I18N.hintProviderFetchFailed, "error");
  }
}

function bindResumeMode() {
  refs.resumeModeFileBtn.addEventListener("click", () => setResumeMode("file"));
  refs.resumeModeManualBtn.addEventListener("click", () => setResumeMode("manual"));

  refs.resumeManualInput.addEventListener("input", () => {
    if (refs.resumeManualInput.value.trim().length >= 20) {
      setFormHint(I18N.hintManualReady, "muted");
    }
  });
}

function bindResumeDropzone() {
  const handleFile = (file) => {
    if (!file) return;
    try {
      validateResumeFile(file);
      state.resumeFile = file;
      refs.fileStatus.textContent = `${I18N.fileReadyPrefix}: ${file.name} (${(file.size / 1024 / 1024).toFixed(2)} MB)`;
      refs.fileStatus.classList.add("is-ready");
      refs.fileStatus.classList.remove("is-error");
      setFormHint(I18N.hintFileReady, "muted");
    } catch (error) {
      state.resumeFile = null;
      const message = normalizeError(error);
      refs.fileStatus.textContent = message;
      refs.fileStatus.classList.add("is-error");
      refs.fileStatus.classList.remove("is-ready");
      setFormHint(message, "error");
    }
  };

  refs.resumeFileInput.addEventListener("change", (event) => handleFile(event.target.files?.[0]));

  ["dragenter", "dragover"].forEach((eventName) => {
    refs.resumeDropzone.addEventListener(eventName, (event) => {
      event.preventDefault();
      refs.resumeDropzone.classList.add("is-dragover");
    });
  });

  ["dragleave", "drop"].forEach((eventName) => {
    refs.resumeDropzone.addEventListener(eventName, (event) => {
      event.preventDefault();
      refs.resumeDropzone.classList.remove("is-dragover");
    });
  });

  refs.resumeDropzone.addEventListener("drop", (event) => handleFile(event.dataTransfer?.files?.[0]));
}

function bindResultActions() {
  refs.generateCodeBtn.addEventListener("click", () => {
    refs.codeGenHint.textContent = I18N.hintCodeNoPermission;
    refs.codeGenHint.classList.add("is-warning");
  });

  refs.savePdfBtn.addEventListener("click", () => {
    if (!refs.finalResumeFrame.srcdoc) {
      setFormHint(I18N.scoreFallback, "error");
      return;
    }

    const win = refs.finalResumeFrame.contentWindow;
    if (!win) {
      setFormHint(I18N.errNetwork, "error");
      return;
    }

    win.focus();
    win.print();
    setFormHint(I18N.hintPdf, "muted");
  });
}

function bindRevealAnimations() {
  const targets = Array.from(document.querySelectorAll("[data-reveal]"));
  if (!targets.length) return;

  if (!window.IntersectionObserver || reduceMotion) {
    targets.forEach((target) => target.classList.add("revealed"));
    return;
  }

  const observer = new IntersectionObserver(
    (entries, obs) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("revealed");
        obs.unobserve(entry.target);
      });
    },
    { threshold: 0.14, rootMargin: "0px 0px -8% 0px" },
  );

  targets.forEach((target) => observer.observe(target));
}

async function bootstrap() {
  refs.scoreTitle.textContent = isEn ? "Fit Score Dials" : "匹配度仪表";
  refs.progressBarTitle.textContent = I18N.progressTitle;
  refs.progressMiniState.textContent = I18N.progressMiniIdle;

  setFormHint(fmt(I18N.hintLoaded, { version: APP_VERSION }), "muted");

  initProgressList();
  setResumeMode("file");

  bindResumeMode();
  bindResumeDropzone();
  bindResultActions();
  bindRevealAnimations();

  refs.progressBarToggle.addEventListener("click", toggleProgressCardCollapsed);
  refs.generateBtn.addEventListener("click", onGenerate);

  refs.jdInput.addEventListener("input", () => {
    if (refs.formHint.classList.contains("is-error")) {
      setFormHint(I18N.hintDefault, "muted");
    }
  });

  await loadServiceStatus();
}

bootstrap();

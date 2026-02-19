(function () {
  const API_BASE = "";

  const chatMessages = document.getElementById("chat-messages");
  const chatForm = document.getElementById("chat-form");
  const chatInput = document.getElementById("chat-input");
  const navBtns = document.querySelectorAll(".nav-btn");
  const chatPanel = document.getElementById("chat-panel");
  const browsePanel = document.getElementById("browse-panel");
  const courseList = document.getElementById("course-list");
  const courseEmpty = document.getElementById("course-empty");
  const filterSector = document.getElementById("filter-sector");
  const filterLevel = document.getElementById("filter-level");
  const filterOccupation = document.getElementById("filter-occupation");
  const filterQ = document.getElementById("filter-q");
  const filterApply = document.getElementById("filter-apply");
  const courseDetailPanel = document.getElementById("course-detail");
  const courseDetailContent = document.getElementById("course-detail-content");
  const backToBrowse = document.getElementById("back-to-browse");

  function api(url, options = {}) {
    const base = API_BASE || "";
    return fetch(base + url, { ...options, headers: { "Content-Type": "application/json", ...options.headers } });
  }

  function appendMessage(role, text, courses = []) {
    const div = document.createElement("div");
    div.className = "message " + role;
    const p = document.createElement("p");
    p.textContent = text;
    div.appendChild(p);
    if (courses && courses.length > 0) {
      const wrap = document.createElement("div");
      wrap.className = "related-courses";
      const title = document.createElement("div");
      title.className = "related-courses-title";
      title.textContent = "Related courses";
      wrap.appendChild(title);
      courses.forEach((c) => {
        const a = document.createElement("a");
        a.href = "#";
        a.className = "course-chip";
        a.textContent = (c.title || c.code || "").slice(0, 40) + (c.code ? " (" + c.code + ")" : "");
        a.addEventListener("click", (e) => {
          e.preventDefault();
          showCourseDetail(c.code);
        });
        wrap.appendChild(a);
      });
      div.appendChild(wrap);
    }
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  async function sendChat() {
    const msg = (chatInput.value || "").trim();
    if (!msg) return;
    chatInput.value = "";
    appendMessage("user", msg);
    const sendBtn = chatForm.querySelector('button[type="submit"]');
    sendBtn.disabled = true;
    try {
      const res = await api("/api/chat", {
        method: "POST",
        body: JSON.stringify({ message: msg }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        appendMessage("bot", "Error: " + (err.detail || res.statusText));
        return;
      }
      const data = await res.json();
      appendMessage("bot", data.reply || "No reply.", data.courses || []);
    } catch (e) {
      appendMessage("bot", "Failed to send. Is the API running? " + e.message);
    } finally {
      sendBtn.disabled = false;
    }
  }

  chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    sendChat();
  });

  navBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const tab = btn.getAttribute("data-tab");
      navBtns.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      btn.setAttribute("aria-pressed", "true");
      navBtns.forEach((b) => {
        if (b !== btn) b.setAttribute("aria-pressed", "false");
      });
      chatPanel.classList.remove("active");
      browsePanel.classList.remove("active");
      courseDetailPanel.setAttribute("hidden", "true");
      if (tab === "chat") {
        chatPanel.classList.add("active");
        chatPanel.removeAttribute("hidden");
        browsePanel.setAttribute("hidden", "true");
      } else {
        browsePanel.classList.add("active");
        browsePanel.removeAttribute("hidden");
        chatPanel.setAttribute("hidden", "true");
        loadFilters();
        loadCourses();
      }
    });
  });

  async function loadFilters() {
    try {
      const res = await api("/api/filters");
      if (!res.ok) return;
      const data = await res.json();
      function fillSelect(el, list) {
        if (!el) return;
        const first = el.options[0];
        el.innerHTML = "";
        if (first) el.appendChild(first);
        (list || []).forEach((name) => {
          const opt = document.createElement("option");
          opt.value = name;
          opt.textContent = name;
          el.appendChild(opt);
        });
      }
      fillSelect(filterSector, data.sectors);
      fillSelect(filterLevel, data.levels);
      fillSelect(filterOccupation, data.occupations);
    } catch (_) {}
  }

  async function loadCourses() {
    const params = new URLSearchParams();
    if (filterSector.value) params.set("sector", filterSector.value);
    if (filterLevel.value) params.set("level", filterLevel.value);
    if (filterOccupation.value) params.set("occupation", filterOccupation.value);
    if (filterQ.value) params.set("q", filterQ.value);
    courseList.innerHTML = "";
    courseEmpty.setAttribute("hidden", "true");
    try {
      const res = await api("/api/courses?" + params.toString());
      if (!res.ok) {
        courseList.innerHTML = "<p class=\"empty-state\">Failed to load courses.</p>";
        return;
      }
      const list = await res.json();
      if (list.length === 0) {
        courseEmpty.removeAttribute("hidden");
        return;
      }
      list.forEach((c) => {
        const card = document.createElement("div");
        card.className = "course-card";
        card.innerHTML =
          "<h3 class=\"course-card-title\">" +
          escapeHtml(c.title) +
          "</h3>" +
          "<div class=\"course-card-meta\">" +
          [c.code, c.sector, c.level, c.min_hours ? c.min_hours + " hrs" : "", c.valid_till].filter(Boolean).join(" · ") +
          "</div>";
        card.addEventListener("click", () => showCourseDetail(c.code));
        courseList.appendChild(card);
      });
    } catch (e) {
      courseList.innerHTML = "<p class=\"empty-state\">Could not load courses. Is the API running?</p>";
    }
  }

  function escapeHtml(s) {
    if (s == null) return "";
    const div = document.createElement("div");
    div.textContent = s;
    return div.innerHTML;
  }

  filterApply.addEventListener("click", () => {
    browsePanel.removeAttribute("hidden");
    courseDetailPanel.setAttribute("hidden", "true");
    loadCourses();
  });

  async function showCourseDetail(code) {
    browsePanel.setAttribute("hidden", "true");
    courseDetailPanel.removeAttribute("hidden");
    courseDetailContent.innerHTML = "<p>Loading…</p>";
    try {
      const res = await api("/api/courses/" + encodeURIComponent(code));
      if (!res.ok) {
        courseDetailContent.innerHTML = "<p>Course not found.</p>";
        return;
      }
      const c = await res.json();
      const rows = [
        ["Code", c.code],
        ["Description", c.description],
        ["Sector", c.sector],
        ["Level", c.level],
        ["Min / Max hours", [c.min_hours, c.max_hours].filter(Boolean).join(" / ")],
        ["Valid till", c.valid_till],
        ["Originally approved", c.originally_approved],
        ["Awarding body", c.awarding_body],
        ["Certifying bodies", c.certifying_bodies],
        ["Proposed occupation", c.proposed_occupation],
        ["Progression pathway", c.progression_pathway],
        ["Qualification adopted", c.qualification_adopted],
      ].filter((r) => r[1]);
      courseDetailContent.innerHTML =
        "<h2>" + escapeHtml(c.title) + "</h2>" +
        rows.map(([k, v]) => "<div class=\"detail-row\"><strong>" + escapeHtml(k) + "</strong> " + escapeHtml(String(v)) + "</div>").join("");
    } catch (e) {
      courseDetailContent.innerHTML = "<p>Failed to load course.</p>";
    }
  }

  backToBrowse.addEventListener("click", () => {
    courseDetailPanel.setAttribute("hidden", "true");
    browsePanel.removeAttribute("hidden");
  });
})();

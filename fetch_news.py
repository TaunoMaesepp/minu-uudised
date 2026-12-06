<!DOCTYPE html>
<html lang="et">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Päevauudised — Eesti ja Tartu</title>
    <style>
        :root {
            --bg: #0b1120;
            --card-bg: #111827;
            --card-hover: #172033;
            --border: rgba(148, 163, 184, 0.16);
            --text: #e2e8f0;
            --text-older: #cbd5e1;
            --muted: #94a3b8;
            --accent: #38bdf8;
            --accent-soft: rgba(56, 189, 248, 0.14);

            /* Ühtsed teemavärvid (Eesti ja Tartu) */
            --topic-poliitika: #60a5fa;
            --topic-majandus: #34d399;
            --topic-teadus: #a78bfa;
            --topic-kultuur: #f472b6;
            --topic-sport: #fb923c;
            --topic-valismaailm: #38bdf8;
            --topic-meelelahutus: #e879f9;
            --topic-varia: #94a3b8;
            --topic-haridus: #facc15;
            --topic-liiklus: #f87171;
            --topic-uritused: #2dd4bf;
        }

        *,
        *::before,
        *::after {
            box-sizing: border-box;
        }

        body {
            margin: 0 auto;
            padding: 16px;
            max-width: 1460px;
            background: var(--bg);
            color: var(--text);
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            line-height: 1.45;
        }

        .site-header {
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: center;
            gap: 14px;
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 14px 18px;
            margin-bottom: 18px;
        }

        .site-title {
            margin: 0;
            font-size: 1.3rem;
        }

        .site-meta {
            font-size: 0.82rem;
            color: var(--muted);
            margin-top: 2px;
        }

        .search-box {
            min-width: 240px;
            flex: 0 1 320px;
        }

        .search-input {
            width: 100%;
            padding: 8px 12px;
            border-radius: 8px;
            border: 1px solid var(--border);
            background: rgba(15, 23, 42, 0.75);
            color: var(--text);
            font-size: 0.9rem;
        }

        .search-input:focus {
            outline: 2px solid var(--accent);
            outline-offset: 1px;
        }

        /* Kolmeveeruline paigutus: vasak 235px | keskmine kõige laiem | parem 235px */
        .app-layout {
            display: grid;
            grid-template-columns: 235px minmax(0, 1fr) 235px;
            align-items: start;
            gap: 18px;
        }

        .sidebar {
            position: sticky;
            top: 16px;
            max-height: calc(100vh - 32px);
            overflow-y: auto;
            padding-right: 4px;
            display: flex;
            flex-direction: column;
            gap: 14px;
        }

        /* Vasaku veeru kategooriaplokid */
        .sidebar-group {
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 10px;
        }

        .sidebar-heading {
            font-size: 0.72rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.6px;
            color: var(--muted);
            margin: 0 0 8px 4px;
        }

        .nav-list {
            display: flex;
            flex-direction: column;
            gap: 6px;
        }

        .nav-btn {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 8px;
            width: 100%;
            padding: 8px 10px;
            border: 1px solid var(--border);
            border-left-width: 3px;
            border-radius: 8px;
            background: rgba(15, 23, 42, 0.55);
            color: var(--text-older);
            font-size: 0.85rem;
            text-align: left;
            cursor: pointer;
            transition: background 0.15s ease, border-color 0.15s ease, color 0.15s ease;
        }

        .nav-btn:hover {
            background: var(--card-hover);
            color: #fff;
        }

        .nav-btn.active {
            background: var(--accent-soft);
            border-color: var(--accent);
            color: #fff;
            font-weight: 600;
        }

        /* Ühtsed teemavärvid (kehtivad võrdselt nii Eesti kui ka Tartu plokkides) */
        [data-cat="Poliitika"]    { --cat-color: var(--topic-poliitika); }
        [data-cat="Majandus"]     { --cat-color: var(--topic-majandus); }
        [data-cat="Teadus"]       { --cat-color: var(--topic-teadus); }
        [data-cat="Kultuur"]      { --cat-color: var(--topic-kultuur); }
        [data-cat="Sport"]        { --cat-color: var(--topic-sport); }
        [data-cat="Välismaailm"]  { --cat-color: var(--topic-valismaailm); }
        [data-cat="Meelelahutus"] { --cat-color: var(--topic-meelelahutus); }
        [data-cat="Varia"]        { --cat-color: var(--topic-varia); }
        [data-cat="Haridus"]      { --cat-color: var(--topic-haridus); }
        [data-cat="Liiklus"]      { --cat-color: var(--topic-liiklus); }
        [data-cat="Üritused"]     { --cat-color: var(--topic-uritused); }

        .nav-btn[data-cat] {
            background: color-mix(in srgb, var(--cat-color) 11%, var(--card-bg));
            border-color: color-mix(in srgb, var(--cat-color) 28%, transparent);
            border-left-color: var(--cat-color);
        }

        .nav-btn[data-cat]:hover {
            background: color-mix(in srgb, var(--cat-color) 18%, var(--card-bg));
            border-color: color-mix(in srgb, var(--cat-color) 50%, transparent);
            border-left-color: var(--cat-color);
            color: #fff;
        }

        .nav-btn[data-cat].active {
            background: color-mix(in srgb, var(--cat-color) 25%, var(--card-bg));
            border-color: color-mix(in srgb, var(--cat-color) 75%, transparent);
            border-left-color: var(--cat-color);
            color: #fff;
            font-weight: 600;
        }

        .nav-label {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }

        .nav-btn[data-cat] .nav-label::before {
            content: "";
            width: 8px;
            height: 8px;
            border-radius: 50%;
            flex-shrink: 0;
            background: var(--cat-color);
            box-shadow: 0 0 0 3px color-mix(in srgb, var(--cat-color) 22%, transparent);
        }

        .nav-count {
            font-size: 0.72rem;
            color: var(--muted);
            white-space: nowrap;
        }

        .nav-btn[data-cat] .nav-count {
            color: color-mix(in srgb, var(--cat-color) 78%, #e2e8f0);
        }

        .content-area {
            min-width: 0;
        }

        .view-header {
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: center;
            gap: 10px;
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 14px 18px;
            margin-bottom: 14px;
        }

        .view-title {
            margin: 0;
            font-size: 1.15rem;
        }

        .view-header-meta {
            display: flex;
            align-items: center;
            gap: 10px;
        }

        .view-subtitle {
            font-size: 0.84rem;
            color: var(--muted);
        }

        .btn-pill {
            padding: 6px 11px;
            border-radius: 8px;
            border: 1px solid var(--border);
            background: rgba(15, 23, 42, 0.65);
            color: var(--text);
            font-size: 0.8rem;
            cursor: pointer;
        }

        .btn-pill.active {
            background: var(--accent-soft);
            border-color: var(--accent);
            color: #fff;
        }

        .digest-box {
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-left: 3px solid var(--accent);
            border-radius: 10px;
            padding: 13px 16px;
            margin-bottom: 16px;
        }

        .digest-box[data-cat] {
            border-left-color: var(--cat-color);
        }

        .digest-header {
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: center;
            gap: 8px;
            margin-bottom: 8px;
        }

        .digest-title {
            font-size: 0.8rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            color: var(--accent);
        }

        .digest-box[data-cat] .digest-title {
            color: var(--cat-color);
        }

        .digest-list {
            margin: 0;
            padding-left: 18px;
            font-size: 0.9rem;
            color: var(--text-older);
        }

        .digest-list li {
            margin-bottom: 4px;
        }

        .news-card {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            gap: 14px;
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-left-width: 3px;
            border-radius: 10px;
            padding: 14px 16px;
            margin-bottom: 10px;
        }

        .news-card[data-cat] {
            border-left-color: var(--cat-color);
        }

        .news-card:hover {
            background: var(--card-hover);
        }

        .news-card-body {
            flex: 1;
            min-width: 0;
        }

        .news-meta {
            display: flex;
            justify-content: space-between;
            gap: 8px;
            font-size: 0.78rem;
            color: var(--muted);
            margin-bottom: 5px;
        }

        .news-cat-pill {
            font-weight: 600;
        }

        .news-card[data-cat] .news-cat-pill {
            color: var(--cat-color);
        }

        .news-title {
            margin: 0 0 6px;
            font-size: 1rem;
        }

        .news-title a {
            color: var(--text);
            text-decoration: none;
        }

        .news-title a:hover {
            color: var(--accent);
            text-decoration: underline;
        }

        .news-summary {
            margin: 0;
            font-size: 0.88rem;
            color: var(--text-older);
        }

        .news-thumb-link {
            flex-shrink: 0;
            display: block;
        }

        .news-thumb {
            width: 128px;
            height: 86px;
            object-fit: cover;
            border-radius: 8px;
            border: 1px solid var(--border);
            background: rgba(15, 23, 42, 0.75);
            display: block;
        }

        /* Parem infotulp (235px) */
        .right-rail {
            position: sticky;
            top: 16px;
            display: flex;
            flex-direction: column;
            gap: 12px;
        }

        .info-card {
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 12px 14px;
        }

        .info-card-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 6px;
            margin-bottom: 7px;
        }

        .info-card-title {
            font-size: 0.75rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            color: var(--muted);
        }

        .info-card-tag {
            font-size: 0.7rem;
            color: var(--muted);
            background: rgba(15, 23, 42, 0.45);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 6px;
            padding: 1px 6px;
            white-space: nowrap;
        }

        .tag-btn {
            cursor: pointer;
            font-family: inherit;
        }

        .tag-btn:hover {
            border-color: var(--accent);
            color: var(--text);
        }

        .info-main-row {
            display: flex;
            align-items: center;
            gap: 10px;
        }

        .info-big-value {
            font-size: 1.2rem;
            font-weight: 700;
            color: var(--accent);
            white-space: nowrap;
        }

        .info-main-meta {
            font-size: 0.8rem;
            color: var(--text-older);
            line-height: 1.28;
            min-width: 0;
        }

        .info-sub {
            font-size: 0.72rem;
            color: var(--muted);
            margin-top: 4px;
        }

        .fuel-rows {
            display: flex;
            flex-direction: column;
            gap: 4px;
            margin-top: 2px;
        }

        .fuel-row {
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            font-size: 0.84rem;
            padding: 3px 0;
            border-bottom: 1px solid rgba(255, 255, 255, 0.06);
        }

        .fuel-row:last-child {
            border-bottom: none;
        }

        .fuel-row strong {
            color: var(--accent);
            font-size: 0.9rem;
            white-space: nowrap;
        }

        .hidden {
            display: none;
        }

        @media (max-width: 1180px) {
            .app-layout {
                grid-template-columns: 235px minmax(0, 1fr);
            }
            .right-rail {
                grid-column: 1 / -1;
                position: static;
                display: grid;
                grid-template-columns: repeat(3, minmax(0, 1fr));
            }
        }

        @media (max-width: 820px) {
            .app-layout {
                grid-template-columns: 1fr;
            }
            .sidebar,
            .right-rail {
                position: static;
                max-height: none;
                overflow-y: visible;
            }
            .right-rail {
                grid-template-columns: 1fr;
            }
        }

        @media (max-width: 560px) {
            .news-thumb {
                width: 96px;
                height: 68px;
            }
        }
    </style>
</head>
<body>
    <header class="site-header">
        <div>
            <h1 class="site-title">Päevauudised</h1>
            <div class="site-meta" id="global-meta">Laadin andmeid...</div>
        </div>
        <div class="search-box">
            <input
                type="search"
                id="search-input"
                class="search-input"
                placeholder="Otsi uudiseid, sündmusi või allikat... (/)"
                aria-label="Otsi uudiseid"
            />
        </div>
    </header>

    <div class="app-layout">
        <!-- Vasak veerg: Eesti ja Tartu uudiste plokid -->
        <aside class="sidebar" id="sidebar-nav" aria-label="Kategooriad"></aside>

        <!-- Keskmine veerg: kõige laiem uudisteala -->
        <main class="content-area">
            <div class="view-header">
                <h2 class="view-title" id="active-view-title">Laadin uudiseid...</h2>
                <div class="view-header-meta">
                    <span class="view-subtitle" id="active-view-subtitle"></span>
                    <button id="today-filter-btn" class="btn-pill" onclick="toggleTodayOnly()">Ainult tänased</button>
                </div>
            </div>

            <section class="digest-box hidden" id="digest-box">
                <div class="digest-header">
                    <span class="digest-title" id="digest-title">AI päeva lühikokkuvõte</span>
                    <button class="btn-pill" id="digest-toggle-btn" onclick="toggleDigestMode()">Näita kogu ploki ülevaadet</button>
                </div>
                <ul class="digest-list" id="digest-list"></ul>
            </section>

            <div id="news-list"></div>
        </main>

        <!-- Parem veerg: ilm, elekter, kütus üksteise all -->
        <aside class="right-rail" aria-label="Tartu ilm, elekter ja kütusehinnad">
            <section class="info-card" id="tartu-weather">
                <div class="info-card-header">
                    <span class="info-card-title">Tartu ilm</span>
                    <span class="info-card-tag">Open-Meteo</span>
                </div>
                <div class="info-main-row">
                    <span class="info-big-value" id="weather-temp">--°</span>
                    <div class="info-main-meta">
                        <div id="weather-desc">Laadin ilma...</div>
                        <div class="info-sub" id="weather-sub">Tartu</div>
                    </div>
                </div>
            </section>

            <section class="info-card" id="electricity-widget">
                <div class="info-card-header">
                    <span class="info-card-title">Elekter (EE)</span>
                    <button type="button" class="info-card-tag tag-btn" id="elec-vat-label" onclick="toggleElectricityVat()" title="Vaheta käibemaksuga / käibemaksuta">koos KM-ga</button>
                </div>
                <div class="info-main-row">
                    <span class="info-big-value" id="elec-now">-- s/kWh</span>
                    <div class="info-main-meta">
                        <div id="elec-avg">Keskmine: --</div>
                        <div class="info-sub" id="elec-minmax">Min -- · Max --</div>
                    </div>
                </div>
            </section>

            <section class="info-card" id="fuel-widget">
                <div class="info-card-header">
                    <span class="info-card-title">Tartu kütus</span>
                    <span class="info-card-tag" id="fuel-source">Ülevaade</span>
                </div>
                <div class="fuel-rows">
                    <div class="fuel-row">
                        <span>Bensiin 95</span>
                        <strong id="fuel-95">-- €/l</strong>
                    </div>
                    <div class="fuel-row">
                        <span>Diisel</span>
                        <strong id="fuel-diesel">-- €/l</strong>
                    </div>
                </div>
                <div class="info-sub" id="fuel-updated">Andmed lisamisel</div>
            </section>
        </aside>
    </div>

    <script>
        const VAT_MULTIPLIER = 1.24;

        let appData = {
            updated_at: "",
            articles: [],
            digest: { highlights: [], regional_overview: "" },
            fuel_prices: null
        };

        let state = {
            scope: "all",       // "all" | "eesti" | "tartu"
            category: "Kõik",
            todayOnly: false,
            digestOverview: false,
            searchQuery: "",
            showVat: true
        };

        let electricitySlots = [];

        function escapeHtml(str) {
            return String(str ?? "")
                .replace(/&/g, "&amp;")
                .replace(/</g, "&lt;")
                .replace(/>/g, "&gt;")
                .replace(/"/g, "&quot;")
                .replace(/'/g, "&#39;");
        }

        function isSafeUrl(url) {
            try {
                const parsed = new URL(url, window.location.href);
                return parsed.protocol === "http:" || parsed.protocol === "https:";
            } catch {
                return false;
            }
        }

        function resolveArticleImage(item) {
            const rawImg = item.image || item.image_url || item.thumbnail || item.img || "";
            return rawImg && isSafeUrl(rawImg) ? rawImg : "";
        }

        function getTallinnDateKey(dateInput) {
            const d = dateInput ? new Date(dateInput) : new Date();
            if (Number.isNaN(d.getTime())) return "";
            return new Intl.DateTimeFormat("sv-SE", {
                timeZone: "Europe/Tallinn",
                year: "numeric",
                month: "2-digit",
                day: "2-digit"
            }).format(d);
        }

        function isTodayTallinn(isoOrDate) {
            if (!isoOrDate) return false;
            return getTallinnDateKey(isoOrDate) === getTallinnDateKey(new Date());
        }

        function setStateFromHash() {
            const hash = window.location.hash.replace(/^#/, "");
            if (!hash) return;
            const params = new URLSearchParams(hash);
            if (params.get("scope")) state.scope = params.get("scope");
            if (params.get("cat")) state.category = params.get("cat");
            if (params.get("q") !== null) state.searchQuery = params.get("q");
            if (params.get("today") === "1") state.todayOnly = true;
        }

        function syncHashFromState() {
            const params = new URLSearchParams();
            if (state.scope !== "all") params.set("scope", state.scope);
            if (state.category !== "Kõik") params.set("cat", state.category);
            if (state.searchQuery.trim()) params.set("q", state.searchQuery.trim());
            if (state.todayOnly) params.set("today", "1");
            const encoded = params.toString();
            window.history.replaceState(null, "", encoded ? `#${encoded}` : window.location.pathname + window.location.search);
        }

        function getActiveBlockLabel() {
            const scopeLabel = state.scope === "eesti"
                ? "Eesti uudised"
                : state.scope === "tartu"
                    ? "Tartu uudised"
                    : "Kõik uudised";
            return state.category === "Kõik" ? scopeLabel : `${scopeLabel} — ${state.category}`;
        }

        function getFilteredArticles() {
            const q = state.searchQuery.trim().toLowerCase();
            return (appData.articles || [])
                .filter(item => {
                    if (state.scope !== "all" && item.scope !== state.scope) return false;
                    if (state.category !== "Kõik" && item.category !== state.category) return false;
                    if (state.todayOnly && !isTodayTallinn(item.published_at)) return false;
                    if (q) {
                        const hay = `${item.title || ""} ${item.summary || ""} ${item.source || ""} ${item.category || ""}`.toLowerCase();
                        if (!hay.includes(q)) return false;
                    }
                    return true;
                })
                .sort((a, b) => new Date(b.published_at || 0) - new Date(a.published_at || 0));
        }

        function buildBlockDigest(blockArticles, blockLabel) {
            if (!Array.isArray(blockArticles) || blockArticles.length === 0) {
                return {
                    highlights: [],
                    overview: ""
                };
            }

            const highlights = blockArticles
                .slice(0, 5)
                .map(item => {
                    const title = (item.title || "").trim();
                    const source = (item.source || "").trim();
                    return source ? `${title} (${source})` : title;
                })
                .filter(Boolean);

            const sources = [...new Set(blockArticles.map(a => (a.source || "").trim()).filter(Boolean))];
            const sourceText = sources.length ? `Allikad: ${sources.slice(0, 4).join(", ")}.` : "";
            const leadTitles = blockArticles.slice(0, 3).map(a => `„${(a.title || "").trim()}”`).filter(Boolean);
            const overview = `Plokis „${blockLabel}” on kokku ${blockArticles.length} uudist. ${sourceText} ${leadTitles.length ? `Fookuses on teemad: ${leadTitles.join(", ")}.` : ""}`.trim();

            return { highlights, overview };
        }

        function renderSidebar() {
            const navEl = document.getElementById("sidebar-nav");
            const articles = appData.articles || [];

            const eestiCats = ["Kõik", "Poliitika", "Majandus", "Teadus", "Kultuur", "Sport", "Välismaailm", "Meelelahutus", "Varia"];
            const tartuCats = ["Kõik", "Poliitika", "Kultuur", "Haridus", "Liiklus", "Üritused"];

            const countFor = (scope, cat) => {
                const list = articles.filter(a => (!scope || a.scope === scope) && (cat === "Kõik" || a.category === cat));
                const todayCount = list.filter(a => isTodayTallinn(a.published_at)).length;
                return todayCount > 0 ? `+${todayCount} | ${list.length}` : `${list.length}`;
            };

            const makeBtn = (label, scope, cat) => {
                const active = state.scope === scope && state.category === cat;
                const catAttr = cat !== "Kõik" ? `data-cat="${escapeHtml(cat)}"` : "";
                return `
                    <button type="button" class="nav-btn ${active ? "active" : ""}" ${catAttr} onclick="selectView('${escapeHtml(scope)}', '${escapeHtml(cat)}')">
                        <span class="nav-label">${escapeHtml(label)}</span>
                        <span class="nav-count">${countFor(scope, cat)}</span>
                    </button>
                `;
            };

            navEl.innerHTML = `
                <div class="sidebar-group">
                    <div class="sidebar-heading">Üldvaade</div>
                    <div class="nav-list">
                        ${makeBtn("Kõik uudised", "all", "Kõik")}
                    </div>
                </div>
                <div class="sidebar-group">
                    <div class="sidebar-heading">Eesti uudised</div>
                    <div class="nav-list">
                        ${eestiCats.map(c => makeBtn(c, "eesti", c)).join("")}
                    </div>
                </div>
                <div class="sidebar-group">
                    <div class="sidebar-heading">Tartu uudised</div>
                    <div class="nav-list">
                        ${tartuCats.map(c => makeBtn(c, "tartu", c)).join("")}
                    </div>
                </div>
            `;
        }

        function renderDigest(blockArticles = getFilteredArticles()) {
            const box = document.getElementById("digest-box");
            const titleEl = document.getElementById("digest-title");
            const listEl = document.getElementById("digest-list");
            const toggleBtn = document.getElementById("digest-toggle-btn");

            const blockLabel = getActiveBlockLabel();
            const digest = buildBlockDigest(blockArticles, blockLabel);
            const highlights = digest.highlights;
            const overview = digest.overview;

            if (state.category !== "Kõik") {
                box.setAttribute("data-cat", state.category);
            } else {
                box.removeAttribute("data-cat");
            }

            if (!highlights.length && !overview) {
                box.classList.add("hidden");
                return;
            }

            box.classList.remove("hidden");
            titleEl.textContent = `AI päeva lühikokkuvõte — ${blockLabel}`;

            if (state.digestOverview && overview) {
                toggleBtn.textContent = "Näita ploki lühikokkuvõtet";
                listEl.innerHTML = `<li>${escapeHtml(overview)}</li>`;
            } else {
                toggleBtn.textContent = "Näita kogu ploki ülevaadet";
                listEl.innerHTML = highlights.map(h => `<li>${escapeHtml(h)}</li>`).join("");
            }
        }

        function renderNews() {
            const listEl = document.getElementById("news-list");
            const titleEl = document.getElementById("active-view-title");
            const subEl = document.getElementById("active-view-subtitle");
            const todayBtn = document.getElementById("today-filter-btn");

            todayBtn.classList.toggle("active", state.todayOnly);

            const blockLabel = getActiveBlockLabel();
            titleEl.textContent = blockLabel;

            const filtered = getFilteredArticles();
            const todayCount = filtered.filter(a => isTodayTallinn(a.published_at)).length;
            subEl.textContent = `Kokku ${filtered.length} kirjet (neist täna ${todayCount})`;

            renderDigest(filtered);

            if (!filtered.length) {
                listEl.innerHTML = `<div class="news-card"><p class="news-summary">Valitud filtritele vastavaid uudiseid ei leitud.</p></div>`;
                return;
            }

            listEl.innerHTML = filtered.map(item => {
                const safeLink = isSafeUrl(item.link) ? escapeHtml(item.link) : "#";
                const ownImg = resolveArticleImage(item);
                const safeImg = ownImg ? escapeHtml(ownImg) : "";
                const catAttr = item.category ? `data-cat="${escapeHtml(item.category)}"` : "";
                const catPart = item.category ? `<span class="news-cat-pill">${escapeHtml(item.category)}</span>` : "";
                const srcPart = item.source ? `<span>${escapeHtml(item.source)}</span>` : "";
                const metaLeft = [catPart, srcPart].filter(Boolean).join(" · ");
                const metaRight = escapeHtml(item.published_raw || "");

                return `
                    <article class="news-card" ${catAttr}>
                        <div class="news-card-body">
                            <div class="news-meta">
                                <span>${metaLeft}</span>
                                <span>${metaRight}</span>
                            </div>
                            <h3 class="news-title">
                                <a href="${safeLink}" target="_blank" rel="noopener noreferrer">${escapeHtml(item.title || "")}</a>
                            </h3>
                            ${item.summary ? `<p class="news-summary">${escapeHtml(item.summary)}</p>` : ""}
                        </div>
                        ${safeImg ? `
                            <a class="news-thumb-link" href="${safeLink}" target="_blank" rel="noopener noreferrer" tabindex="-1" aria-hidden="true">
                                <img
                                    class="news-thumb"
                                    src="${safeImg}"
                                    alt=""
                                    loading="lazy"
                                    onerror="this.parentElement.remove()"
                                />
                            </a>
                        ` : ""}
                    </article>
                `;
            }).join("");
        }

        function renderAll() {
            const metaEl = document.getElementById("global-meta");
            metaEl.textContent = appData.updated_at
                ? `Uuendatud: ${appData.updated_at} (Europe/Tallinn)`
                : "Andmed laaditud";

            renderSidebar();
            renderNews();
            renderFuelCard(appData.fuel_prices);
            renderElectricityCard(electricitySlots);
            syncHashFromState();
        }

        function selectView(scope, category) {
            state.scope = scope;
            state.category = category;
            renderAll();
        }

        function toggleTodayOnly() {
            state.todayOnly = !state.todayOnly;
            renderAll();
        }

        function toggleDigestMode() {
            state.digestOverview = !state.digestOverview;
            renderDigest();
        }

        /* Tartu ilm — Open-Meteo */
        function weatherCodeToText(code) {
            const map = {
                0: "Selge",
                1: "Peamiselt selge",
                2: "Vahelduv pilvisus",
                3: "Pilves",
                45: "Udu",
                48: "Härmatisudu",
                51: "Nõrk uduvihm",
                61: "Nõrk vihm",
                63: "Mõõdukas vihm",
                71: "Nõrk lumesadu",
                73: "Mõõdukas lumesadu",
                80: "Hoovihm",
                95: "Äike"
            };
            return map[code] || "Tartu ilm";
        }

        async function loadTartuWeather() {
            try {
                const url = "https://api.open-meteo.com/v1/forecast?latitude=58.3776&longitude=26.729&current=temperature_2m,apparent_temperature,weather_code,wind_speed_10m&timezone=Europe%2FTallinn";
                const res = await fetch(url);
                if (!res.ok) throw new Error("Weather HTTP error");
                const data = await res.json();
                const cur = data.current || {};

                const temp = typeof cur.temperature_2m === "number" ? `${Math.round(cur.temperature_2m)}°` : "--°";
                const feels = typeof cur.apparent_temperature === "number" ? `Tajutav ${Math.round(cur.apparent_temperature)}°` : "";
                const wind = typeof cur.wind_speed_10m === "number" ? `Tuul ${cur.wind_speed_10m.toFixed(1)} m/s` : "";

                document.getElementById("weather-temp").textContent = temp;
                document.getElementById("weather-desc").textContent = weatherCodeToText(cur.weather_code);
                document.getElementById("weather-sub").textContent = [feels, wind].filter(Boolean).join(" · ") || "Tartu";
            } catch {
                document.getElementById("weather-desc").textContent = "Ilmateade pole saadaval";
            }
        }

        /* Elekter (EE) — Elering NPS */
        function formatSentsPerKwh(eurPerMwh, withVat = true) {
            const sents = eurPerMwh * 0.1;
            return (withVat ? sents * VAT_MULTIPLIER : sents).toFixed(1);
        }

        function renderElectricityCard(slots) {
            const nowEl = document.getElementById("elec-now");
            const avgEl = document.getElementById("elec-avg");
            const minmaxEl = document.getElementById("elec-minmax");
            const vatBtn = document.getElementById("elec-vat-label");

            vatBtn.textContent = state.showVat ? "koos KM-ga" : "KM-ta";

            if (!Array.isArray(slots) || slots.length === 0) {
                nowEl.textContent = "-- s/kWh";
                avgEl.textContent = "Keskmine: --";
                minmaxEl.textContent = "Min -- · Max --";
                return;
            }

            const nowMs = Date.now();
            const currentSlot = slots.find(s => nowMs >= s.startMs && nowMs < s.endMs) || slots[0];
            const values = slots.map(s => Number(formatSentsPerKwh(s.eurPerMwh, state.showVat)));

            const currentVal = formatSentsPerKwh(currentSlot.eurPerMwh, state.showVat);
            const avgVal = (values.reduce((acc, v) => acc + v, 0) / values.length).toFixed(1);
            const minVal = Math.min(...values).toFixed(1);
            const maxVal = Math.max(...values).toFixed(1);

            nowEl.textContent = `${currentVal} s/kWh`;
            avgEl.textContent = `Keskmine: ${avgVal} s/kWh`;
            minmaxEl.textContent = `Min ${minVal} · Max ${maxVal}`;
        }

        function toggleElectricityVat() {
            state.showVat = !state.showVat;
            renderElectricityCard(electricitySlots);
        }

        async function loadElectricityPrices() {
            try {
                const now = new Date();
                const startIso = new Date(now.getTime() - 12 * 3600 * 1000).toISOString();
                const endIso = new Date(now.getTime() + 24 * 3600 * 1000).toISOString();
                const url = `https://dashboard.elering.ee/api/nps/price?start=${encodeURIComponent(startIso)}&end=${encodeURIComponent(endIso)}`;

                const res = await fetch(url);
                if (!res.ok) throw new Error("Elering HTTP error");
                const json = await res.json();
                const eeList = json?.data?.ee;
                if (!Array.isArray(eeList) || !eeList.length) throw new Error("No EE slots");

                electricitySlots = eeList
                    .filter(row => typeof row.price === "number" && typeof row.timestamp === "number")
                    .map(row => {
                        const startMs = row.timestamp * 1000;
                        return {
                            startMs,
                            endMs: startMs + 3600 * 1000,
                            eurPerMwh: row.price
                        };
                    });

                renderElectricityCard(electricitySlots);
            } catch {
                renderElectricityCard([]);
            }
        }

        /* Tartu kütusehinnad */
        function renderFuelCard(fuelData) {
            const f95El = document.getElementById("fuel-95");
            const dieselEl = document.getElementById("fuel-diesel");
            const sourceEl = document.getElementById("fuel-source");
            const updatedEl = document.getElementById("fuel-updated");

            if (!fuelData) {
                f95El.textContent = "-- €/l";
                dieselEl.textContent = "-- €/l";
                updatedEl.textContent = "Andmed puuduvad";
                return;
            }

            const unit = escapeHtml(fuelData.unit || "€/l");
            const v95 = fuelData.bensiin_95 && fuelData.bensiin_95 !== "--"
                ? `${escapeHtml(fuelData.bensiin_95)} ${unit}`
                : `-- ${unit}`;
            const vDiesel = fuelData.diisel && fuelData.diisel !== "--"
                ? `${escapeHtml(fuelData.diisel)} ${unit}`
                : `-- ${unit}`;

            f95El.textContent = v95;
            dieselEl.textContent = vDiesel;
            if (fuelData.source) {
                sourceEl.textContent = escapeHtml(fuelData.source);
            }
            updatedEl.textContent = fuelData.updated_at
                ? `Uuendatud: ${escapeHtml(fuelData.updated_at)}`
                : "Tartu ülevaade";
        }

        async function loadNewsJson() {
            try {
                const res = await fetch(`./news.json?t=${Date.now()}`);
                if (!res.ok) throw new Error("news.json load error");
                const data = await res.json();
                appData = {
                    updated_at: data.updated_at || "",
                    articles: Array.isArray(data.articles) ? data.articles : [],
                    digest: data.digest || { highlights: [], regional_overview: "" },
                    fuel_prices: data.fuel_prices || null
                };
            } catch {
                document.getElementById("global-meta").textContent = "news.json laadimine ebaõnnestus";
            }
            renderAll();
        }

        document.getElementById("search-input").addEventListener("input", e => {
            state.searchQuery = e.target.value;
            renderNews();
            syncHashFromState();
        });

        window.addEventListener("keydown", e => {
            if (e.key === "/" && document.activeElement !== document.getElementById("search-input")) {
                e.preventDefault();
                document.getElementById("search-input").focus();
            }
        });

        window.addEventListener("hashchange", () => {
            setStateFromHash();
            document.getElementById("search-input").value = state.searchQuery;
            renderAll();
        });

        setStateFromHash();
        document.getElementById("search-input").value = state.searchQuery;
        renderAll();
        loadNewsJson();
        loadTartuWeather();
        loadElectricityPrices();
    </script>
</body>
</html>

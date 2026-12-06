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

        /* Teemaplokkide värvid */
        .nav-btn[data-cat="Poliitika"]    { --cat-color: #60a5fa; }
        .nav-btn[data-cat="Majandus"]     { --cat-color: #34d399; }
        .nav-btn[data-cat="Teadus"]       { --cat-color: #a78bfa; }
        .nav-btn[data-cat="Kultuur"]      { --cat-color: #f472b6; }
        .nav-btn[data-cat="Sport"]        { --cat-color: #fb923c; }
        .nav-btn[data-cat="Välismaailm"]  { --cat-color: #38bdf8; }
        .nav-btn[data-cat="Meelelahutus"] { --cat-color: #e879f9; }
        .nav-btn[data-cat="Varia"]        { --cat-color: #94a3b8; }
        .nav-btn[data-cat="Haridus"]      { --cat-color: #facc15; }
        .nav-btn[data-cat="Liiklus"]      { --cat-color: #f87171; }
        .nav-btn[data-cat="Üritused"]     { --cat-color: #2dd4bf; }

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

        .digest-header {
            display: flex;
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
            border-radius: 10px;
            padding: 14px 16px;
            margin-bottom: 10px;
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

        .news-thumb {
            width: 124px;
            height: 84px;
            object-fit: cover;
            border-radius: 8px;
            border: 1px solid var(--border);
            flex-shrink: 0;
            background: rgba(15, 23, 42, 0.6);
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
            border: 1px solid rgba(255, 255,

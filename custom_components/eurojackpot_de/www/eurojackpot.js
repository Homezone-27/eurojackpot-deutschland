/* Eurojackpot Deutschland: Seite und Dashboard-Karte */
(() => {
  if (window.__eurojackpotDe) return;
  window.__eurojackpotDe = true;
  const DOMAIN = "eurojackpot_de";
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
  const eur = (n, d = 2) => Number(n || 0).toLocaleString("de-DE", { style: "currency", currency: "EUR", minimumFractionDigits: d, maximumFractionDigits: d });
  const day = (iso) => new Date(iso + "T12:00").toLocaleDateString("de-DE", { weekday: "short", day: "2-digit", month: "2-digit", year: "numeric" });
  const DAYS = { "1": "Di", "4": "Fr", "1,4": "Di + Fr" };
  // Über welche Karte Lotto Hessen geöffnet wurde. Der Import landet dann wieder in diesem Dashboard statt auf der Seite.
  const BACK = "eurojackpot_de_back", BACK_MS = 2 * 60 * 60 * 1000;
  const setBack = (path) => { try { path ? localStorage.setItem(BACK, JSON.stringify({ path, at: Date.now() })) : localStorage.removeItem(BACK); } catch { /* ohne Speicher bleibt es bei der Seite */ } };
  const takeBack = () => {
    let b = null;
    try { b = JSON.parse(localStorage.getItem(BACK)); } catch { /* unlesbar */ }
    setBack(null);
    return b && /^\/[^/\\]/.test(b.path) && Date.now() - b.at < BACK_MS ? b.path : null;
  };
  const base = (url) => { try { return new URL(url).hostname.split(".").slice(-2).join("."); } catch { return ""; } };
  const FIELDS = ["numbers", "next_draw", "deadline", "jackpot", "tickets", "stake", "winnings", "balance", "account"];

  const CSS = `
    :host{display:block;color:var(--primary-text-color);--ej-gold:#fca311}
    *{box-sizing:border-box} a:not(.btn),a.plain{color:var(--primary-color)} h2{font-size:1.1rem;font-weight:600;margin:0 0 12px} p{margin:0 0 12px;line-height:1.5}
    .muted{color:var(--secondary-text-color)} .small{font-size:.85rem}
    .top{display:flex;flex-wrap:wrap;gap:12px 32px;justify-content:space-between;margin-bottom:16px}
    .big{font-size:1.9rem;font-weight:700;line-height:1.15}
    .balls{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
    .b{width:34px;height:34px;border-radius:50%;display:grid;place-items:center;font-weight:600;font-variant-numeric:tabular-nums;border:2px solid var(--divider-color)}
    .b.e{border-color:var(--ej-gold)} .b.on{background:var(--primary-text-color);border-color:var(--primary-text-color);color:var(--card-background-color)} .b.e.on{background:var(--ej-gold);border-color:var(--ej-gold);color:#14213d}
    .sm .b{width:28px;height:28px;font-size:.85rem} .plus{padding:0 2px}
    .ticket{border-top:1px solid var(--divider-color);padding:14px 0} .ticket:last-child{padding-bottom:0}
    .head{display:flex;gap:12px;justify-content:space-between;align-items:flex-start;margin-bottom:8px}
    .row{display:flex;flex-wrap:wrap;gap:4px 12px;align-items:center;justify-content:space-between;padding:4px 0}
    .win{font-weight:600;color:color-mix(in srgb,var(--success-color,#2e7d32) 70%,var(--primary-text-color))}
    .sum{display:flex;flex-wrap:wrap;gap:8px 32px;border-top:1px solid var(--divider-color);padding-top:14px;margin-top:14px}
    a.btn,button{font:inherit;font-weight:600;border:0;border-radius:8px;padding:10px 16px;min-height:44px;cursor:pointer;background:var(--primary-color);color:var(--text-primary-color,#fff);text-decoration:none;display:inline-flex;align-items:center}
    button.plain,a.btn.plain{background:none;color:var(--primary-color);padding:8px} button:disabled{opacity:.5}
    :focus-visible{outline:3px solid var(--ej-gold);outline-offset:2px}
    details>summary{cursor:pointer;padding:6px 0;min-height:32px}
        label{display:block;font-weight:500;font-size:.9rem} input,textarea,select{font:inherit;width:100%;margin-top:4px;padding:10px;min-height:44px;border:1px solid var(--divider-color);border-radius:8px;background:var(--secondary-background-color);color:inherit}
        textarea{min-height:110px;font-family:ui-monospace,monospace} .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin:12px 0}
        .act{display:flex;flex-wrap:wrap;gap:8px;align-items:center} .msg{margin-top:12px;font-weight:500} .err{color:var(--error-color,#c62828)}
        ol{margin:0 0 12px;padding-left:20px;line-height:1.7}
        table{width:100%;border-collapse:collapse;font-size:.85rem;font-variant-numeric:tabular-nums} th,td{text-align:right;padding:5px 0;border-bottom:1px solid var(--divider-color)} th:first-child,td:first-child{text-align:left} th{font-weight:500;color:var(--secondary-text-color)} tr.mine td{font-weight:700}`;

  const balls = (main, euro, hits, eh) => `<div class="balls">${main.map((n) => `<span class="b ${hits.includes(n) ? "on" : ""}">${n}</span>`).join("")}<span class="plus">+</span>${euro.map((n) => `<span class="b e ${eh.includes(n) ? "on" : ""}">${n}</span>`).join("")}</div>`;

  function read(hass) {
    const out = {};
    for (const e of Object.values(hass.entities || {}))
      if (e.platform === DOMAIN && FIELDS.includes(e.translation_key)) out[e.translation_key] = hass.states[e.entity_id];
    return out;
  }
  // Bundesland aus den Einstellungen der Integration, steht als Attribut am Sensor Annahmeschluss
  const landOf = (hass) => {
    const a = read(hass).deadline?.attributes || {};
    return { code: a.state_code || "he", lottery: a.lottery || "Lotto Hessen", url: /^https:\/\//.test(a.lotto_url || "") ? a.lotto_url : "https://www.lotto-hessen.de/mein-lotto/spielscheine/spielscheine", tested: a.import_tested !== false };
  };
  const val = (s) => (s && !["unknown", "unavailable"].includes(s.state) ? s.state : null);

  function ticketHtml(t, del) {
    const r = t.result;
    const status = t.finished ? "Abgelaufen" : t.waiting ? "Wartet auf Ergebnis" : r ? `Läuft${t.remaining ? `, noch ${t.remaining}` : ""}` : `Ab ${day(t.first)}`;
    const rows = t.rows.map((x, i) => {
      const e = r && r.rows[i];
      const txt = !e ? "" : e.class ? `<span class="win">${esc(e.text)}: ${e.amount ? eur(e.amount) : "Quote folgt"}</span>` : `<span class="muted small">${esc(e.text)}</span>`;
      return `<div class="row sm">${balls(x.main, x.euro, e ? e.hits : [], e ? e.euro_hits : [])}${txt}</div>`;
    }).join("");
    return `<div class="ticket"><div class="head"><div><strong>${esc(t.name)}</strong><div class="muted small">${DAYS[t.days.join()] || ""}, ${t.draws ? (t.draws === 1 ? "1 Ziehung" : `${t.draws} Ziehungen`) : "unbegrenzt"}. ${status}</div></div>
      <div style="text-align:right"><strong>${eur(t.winnings)}</strong><div class="muted small">Einsatz ${eur(t.stake)}</div></div></div>
      ${r ? `<div class="small muted">Verglichen mit ${day(r.date)}</div>` : ""}
      ${t.rows.length > 4 ? `<details ${r && r.wins ? "open" : ""}><summary>${t.rows.length} Reihen${r ? `, ${r.wins} mit Gewinn` : ""}</summary>${rows}</details>` : rows}
      ${del ? `<button class="plain" data-del="${esc(t.id)}" data-name="${esc(t.name)}">Schein löschen</button>` : ""}</div>`;
  }

  const KL = ["5 + 2", "5 + 1", "5", "4 + 2", "4 + 1", "3 + 2", "4", "2 + 2", "3 + 1", "3", "1 + 2", "2 + 1"];
  function prizeTable(n, tickets) {
    if (!n.numbers) return "";
    if (!n.prizes_complete) return `<p class="small muted" style="margin:10px 0 0">Die Quoten sind noch nicht veröffentlicht.</p>`;
    const mine = {};
    for (const t of tickets) if (t.result && t.result.date === n.date) for (const x of t.result.rows) if (x.class) mine[x.class] = (mine[x.class] || 0) + 1;
    return `<details class="quoten" style="margin-top:10px"><summary class="small">Quoten vom ${day(n.date)}</summary><table><thead><tr><th>Klasse</th><th>Richtige</th><th>Gewinner</th><th>Quote</th></tr></thead><tbody>${KL.map((k, i) => {
      const w = n.winners[i + 1] || 0;
      return `<tr class="${mine[i + 1] ? "mine" : ""}"><td>${i + 1}${mine[i + 1] ? ` (du: ${mine[i + 1]}×)` : ""}</td><td>${k}</td><td>${w.toLocaleString("de-DE")}</td><td>${n.prizes[i + 1] ? eur(n.prizes[i + 1]) : "unbesetzt"}</td></tr>`;
    }).join("")}</tbody></table></details>`;
  }

  function overview(hass, opt) {
    const s = read(hass);
    if (!s.numbers) return `<p>Eurojackpot ist noch nicht eingerichtet: Einstellungen, Geräte &amp; Dienste, Integration hinzufügen.</p>`;
    const n = s.numbers.attributes, jp = val(s.jackpot), nx = val(s.next_draw), dl = val(s.deadline);
    const fmt = (iso, o) => new Date(iso).toLocaleString("de-DE", { timeZone: "Europe/Berlin", ...o });
    let list = s.tickets?.attributes.tickets || [];
    if (opt.active) list = list.filter((t) => !t.finished || (t.result && n.date === t.result.date));
    list = [...list].sort((a, b) => a.finished - b.finished || b.first.localeCompare(a.first));
    return `<div class="top"><div><div class="muted small">Nächster Jackpot</div><div class="big">${jp ? `${(jp / 1e6).toLocaleString("de-DE", { maximumFractionDigits: 1 })} Mio. €` : "wird ermittelt"}</div>
      <div class="small">${nx ? fmt(nx, { weekday: "long", day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }) + " Uhr" : ""}</div>
      <div class="small muted">${dl ? `Annahmeschluss ${fmt(dl, { hour: "2-digit", minute: "2-digit" })} Uhr` : ""}</div></div>
      ${n.numbers ? `<div><div class="muted small" style="margin-bottom:6px">Gezogen am ${day(n.date)}</div>${balls(n.numbers, n.euro_numbers, n.numbers, n.euro_numbers)}</div>` : ""}</div>
      ${opt.prizes === false ? "" : prizeTable(n, s.tickets?.attributes.tickets || [])}
      ${opt.tickets === false ? "" : list.length ? list.map((t) => ticketHtml(t, opt.del)).join("") : `<div class="ticket muted">Kein aktueller Schein eingetragen.</div>`}
      ${opt.sums === false ? "" : `      <div class="sum small"><span>Einsatz <strong>${eur(val(s.stake))}</strong></span><span>Gewinne <strong>${eur(val(s.winnings))}</strong></span><span>Saldo <strong>${eur(val(s.balance))}</strong></span></div>
      ${val(s.account) !== null ? `<p class="small" style="margin:10px 0 0">Lotto-Guthaben <strong>${eur(val(s.account))}</strong> <span class="muted">Stand ${fmt(s.account.attributes.updated_at, { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" })} Uhr</span></p>` : ""}`}
      <p class="muted small" style="margin:12px 0 0">Inoffiziell, alle Angaben ohne Gewähr. Teilnahme ab 18 Jahren. Glücksspiel kann süchtig machen. Hilfe: <a href="https://www.check-dein-spiel.de" target="_blank" rel="noopener">check-dein-spiel.de</a>, Telefon 0800 1372700 (kostenlos und anonym)</p>`;
  }
  const FORM = `<form id="form">
          <label>Reihen, eine pro Zeile<textarea name="numbers" required placeholder="3 14 25 36 47 + 2 9"></textarea></label>
          <div class="grid"><label>Name<input name="name" maxlength="60" placeholder="Mein Schein"></label>
          <label>Erste Ziehung<input name="first_draw" type="date" required></label>
          <label>Spieltage<select name="days"><option value="tue">Dienstag</option><option value="fri">Freitag</option><option value="both">Dienstag und Freitag</option></select></label>
          <label>Ziehungen (0 = unbegrenzt)<input name="draws" type="number" min="0" max="520" value="1"></label>
          <label>Gebühr in €<input name="fee" type="number" min="0" max="100" step="0.01" value="0.20"></label></div>
          <div class="act"><button type="submit">Schein speichern</button><button type="button" class="plain" id="rnd">Zufallsreihe einfügen</button></div>
          <div class="msg" id="fmsg" role="status"></div></form>`;

  const signature = (hass) => Object.values(read(hass)).map((s) => s && s.last_updated + s.state).join("|");

  const IMPORT = `<p class="small" id="exp" hidden><strong>Experimentell:</strong> Geprüft ist das Einlesen bisher nur mit Lotto Hessen. Vergleiche die Vorschau bitte genau mit deinem Schein.</p>
          <ol><li><a id="lotto" target="_blank" rel="noopener"><span class="land"></span> öffnen</a>, selbst anmelden und den Eurojackpot-Schein anklicken.</li>
          <li>Dort auf das Lesezeichen <strong>An Home Assistant senden</strong> klicken.</li><li>Hier die Reihen prüfen und speichern.</li></ol>
          <p class="small muted">Einmalig einrichten: Diesen Knopf mit der Maus in die Lesezeichenleiste ziehen. Er funktioniert in allen Bundesländern. Dein Passwort bleibt auf der Lotto-Seite. Öffnest du die Lotto-Seite über den Link oben, landen die Daten wieder in diesem Tab. <span id="money">Das Lesezeichen überträgt auch dein Guthaben, auf jeder Seite von Lotto Hessen, solange du angemeldet bist.</span></p>
          <a class="btn" id="bm" draggable="true">An Home Assistant senden</a><p class="small" style="margin:8px 0 0">Sendet an <strong id="bmhost"></strong>. Für eine andere Instanz oder Adresse den Knopf dort neu in die Leiste ziehen.</p>
          <details style="margin-top:12px"><summary>Ohne Lesezeichen, z. B. am Handy</summary><p class="small">Auf der Seite des Scheins alles markieren, kopieren und hier einfügen.</p>
          <label>Kopierter Text<textarea id="paste"></textarea></label><button id="check" style="margin-top:8px">Prüfen</button></details><div class="msg" id="imsg" role="status"></div>`;

  // Läuft auf der Lotto-Seite, erst nach Klick auf das Lesezeichen. Lange Nummern (Kunden-, Auftrags-, Losnummer),
  // IBAN und E-Mail-Adressen bleiben dort. Die Daten gehen nur an die eigene Home-Assistant-Adresse.
  function grab(origin) {
    const jp = /euro\s*-?jackpot/i, body = document.body, main = document.querySelector("main");
    const t = main && jp.test(main.innerText) ? main.innerText : body.innerText;
    const hessen = /(^|\.)lotto-hessen\.de$/.test(location.hostname);
    const clean = (x) => x.replace(/[A-Z]{2}\d{2}(?: ?[\dA-Z]{4}){3,}[ \dA-Z]{0,4}/g, "").replace(/\S+@\S+/g, "").replace(/\d{6,}/g, "");
    const a = t.search(/\d+\s+Tipps?,/), m = t.match(/Bearbeitungsgebühr:\s*[\d.,]+/);
    const g = hessen && body.textContent.match(/Guthaben Lotterien:?\s*(?:Guthaben Schnelles\s+Spiel:?\s*)?([\d.]+,\d{2})/);
    let x = "";
    if (a >= 0 && m && t.includes("Eurojackpot")) x = "Eurojackpot\n" + clean(t.slice(a, m.index + m[0].length));
    else if (!hessen && jp.test(t)) x = clean(t.slice(t.search(jp))).slice(0, 12000);
    if (!x && !g) { alert("Bitte anmelden und einen Eurojackpot-Schein öffnen."); return; }
    const u = origin + "/eurojackpot#import=" + encodeURIComponent(x) + (g ? "&guthaben=" + g[1].replace(/\./g, "").replace(",", ".") : "");
    let o = null;
    try { o = window.opener && !window.opener.closed; } catch (e) { /* kein Zugriff */ }
    if (o) window.open(u, "ha-main-window"); else location.href = u;
  }
  const bookmarklet = () => "javascript:" + encodeURIComponent(`(${grab})(${JSON.stringify(location.origin)})`);
  const DAY_KEY = { "1": "tue", "4": "fri", "1,4": "both" };

  class Base extends HTMLElement {
    _import() {
      const bm = this._q("#bm");
      // Über diesen Namen findet das Lesezeichen den Tab wieder. Home Assistant setzt ihn nach jedem Laden selbst.
      for (const a of this.shadowRoot.querySelectorAll("#lotto,#play")) a.onclick = (e) => {
        if (base(a.href) !== base(this._land?.url)) return;
        setBack(this._back?.());
        if (window.name !== "ha-main-window") window.name = "ha-main-window";
        if (window.open(a.href, "eurojackpot_lotto")) e.preventDefault();
      };
      bm.href = bookmarklet();
      bm.textContent = `An Home Assistant senden (${location.host})`;
      this._q("#bmhost").textContent = location.origin;
      bm.onclick = (e) => { e.preventDefault(); this._say("#imsg", "Bitte in die Lesezeichenleiste ziehen und dann auf der Lotto-Seite anklicken."); };
      this._q("#check").onclick = () => this._preview(this._q("#paste").value);
    }
    _applyLand() {
      const land = landOf(this._h);
      if (this._land?.code === land.code && this._land.url === land.url && this._landRoot === this._q("#view")) return;
      this._land = land;
      this._landRoot = this._q("#view");
      for (const e of this.shadowRoot.querySelectorAll(".land")) e.textContent = land.lottery;
      const set = (sel, fn) => { const e = this._q(sel); if (e) fn(e); };
      set("#lotto", (e) => { e.href = land.url; });
      set("#play", (e) => { const own = this._c?.play_url; e.href = /^https:\/\//.test(own || "") ? own : land.url; });
      set("#exp", (e) => { e.hidden = land.tested; });
      set("#money", (e) => { e.hidden = land.code !== "he"; });
    }
    _takeHash() {
      if (!location.hash.startsWith("#import=")) return;
      const [raw, money] = location.hash.slice(8).split("&guthaben=");
      let t = "";
      try { t = decodeURIComponent(raw); } catch { /* unlesbar */ }
      history.replaceState(history.state, "", location.pathname + location.search);
      const amount = /^\d+(\.\d{1,2})?$/.test(money || "") ? Number(money) : null;
      if (amount !== null) this._run("#bmsg", () => this._call("set_balance", { amount }, false), `Lotto-Guthaben aktualisiert: ${eur(amount)}.`);
      if (t || amount === null) this._preview(t);
    }
    async _preview(text) {
      const t = await this._run("#imsg", () => this._call("import_ticket", { text, preview: true }), "");
      const box = this._q("#prev");
      if (!t) { box.hidden = true; const d = this._q("#imp"); if (d) d.open = true; this._q("#imsg").scrollIntoView({ block: "center" }); return; }
      box.hidden = false;
      if (t.draft) { this._draft(box, t); return; }
      box.innerHTML = `<h2>${t.exists ? "Dieser Schein ist schon eingetragen" : "Stimmt dieser Schein?"}</h2><p>${t.rows.length} Reihen, ${DAYS[t.days.join()]}, ${t.draws === 1 ? "1 Ziehung am " + day(t.first) : `${t.draws} Ziehungen vom ${day(t.first)} bis ${day(t.last)}`}. Einsatz ${eur(t.rows.length * 2 * t.draws + t.fee)} inklusive ${eur(t.fee)} Gebühr.</p>
        ${t.rows.map((r) => `<div class="row sm">${balls(r.main, r.euro, [], [])}</div>`).join("")}
        ${t.exists ? "" : `<label style="margin:12px 0">Name<input id="pn" maxlength="60" placeholder="Schein vom ${day(t.first)}"></label>`}
        <div class="act">${t.exists ? "" : `<button id="ps">Schein speichern</button>`}<button class="plain" id="pc">${t.exists ? "Schließen" : "Verwerfen"}</button></div><div class="msg" id="pmsg" role="status"></div>`;
      this._q("#pc").onclick = () => { box.hidden = true; };
      const save = this._q("#ps");
      if (save) save.onclick = async () => { save.disabled = true; if (await this._run("#pmsg", () => this._call("import_ticket", { text, name: this._q("#pn").value }), "")) this._saved(box); else save.disabled = false; };
      box.scrollIntoView({ block: "start" });
    }
    // Text ohne eigene Vorlage: alles ist änderbar, gespeichert wird erst nach dem Prüfen.
    _draft(box, t) {
      const nx = val(read(this._h).next_draw), next = nx ? new Date(nx).toLocaleDateString("sv-SE", { timeZone: "Europe/Berlin" }) : "";
      const first = t.first || next, wd = first ? new Date(first + "T12:00").getDay() : 0;
      const days = t.days ? DAY_KEY[t.days.join()] : wd === 2 ? "tue" : wd === 5 ? "fri" : "both";
      const open = [[t.first, "erste Ziehung"], [t.draws, "Anzahl Ziehungen"], [t.days, "Spieltage"], [t.fee, "Gebühr"]].filter(([v]) => v === null).map(([, n]) => n);
      box.innerHTML = `<h2>Bitte genau prüfen</h2><p>${t.rows.length === 1 ? "1 Reihe" : `${t.rows.length} Reihen`} erkannt. Vergleiche Anzahl und Zahlen mit deinem Schein und ändere, was nicht stimmt.</p>
        ${open.length ? `<p><strong>Nicht erkannt, bitte selbst eintragen:</strong> ${open.join(", ")}.</p>` : ""}
        <form id="dform"><label>Reihen, eine pro Zeile<textarea name="numbers" required>${t.rows.map((r) => `${r.main.join(" ")} + ${r.euro.join(" ")}`).join("\n")}</textarea></label>
        <div class="grid"><label>Name<input name="name" maxlength="60" placeholder="Mein Schein"></label><label>Erste Ziehung<input name="first_draw" type="date" required value="${esc(first)}"></label>
        <label>Spieltage<select name="days">${[["tue", "Dienstag"], ["fri", "Freitag"], ["both", "Dienstag und Freitag"]].map(([v, n]) => `<option value="${v}" ${v === days ? "selected" : ""}>${n}</option>`).join("")}</select></label>
        <label>Ziehungen (0 = unbegrenzt)<input name="draws" type="number" min="0" max="520" required value="${t.draws ?? 1}"></label>
        <label>Gebühr in €<input name="fee" type="number" min="0" max="100" step="0.01" required value="${t.fee ?? 0}"></label></div>
        <div class="act"><button id="ps">Schein speichern</button><button type="button" class="plain" id="pc">Verwerfen</button></div></form><div class="msg" id="pmsg" role="status"></div>`;
      this._q("#pc").onclick = () => { box.hidden = true; };
      this._q("#dform").onsubmit = async (e) => {
        e.preventDefault();
        const d = Object.fromEntries(new FormData(e.target)), b = this._q("#ps");
        b.disabled = true;
        if (await this._run("#pmsg", () => this._call("add_ticket", { ...d, draws: Number(d.draws), fee: Number(d.fee) }), "")) this._saved(box);
        else b.disabled = false;
      };
      box.scrollIntoView({ block: "start" });
    }
    _saved(box) { box.hidden = true; this._say(this._q("#imp")?.open === false ? "#bmsg" : "#imsg", "Schein gespeichert."); }
    _q(s) { return this.shadowRoot.querySelector(s); }
    _form() {
      const f = this._q("#form"), nx = val(read(this._h).next_draw);
      if (nx) { const d = new Date(nx); f.first_draw.value = d.toLocaleDateString("sv-SE", { timeZone: "Europe/Berlin" }); f.days.value = new Date(f.first_draw.value + "T12:00").getDay() === 2 ? "tue" : "fri"; }
      this._q("#rnd").onclick = () => { f.numbers.value = (f.numbers.value.trim() + "\n" + this._pick(5, 50) + " + " + this._pick(2, 12)).trim(); };
      f.onsubmit = async (e) => {
        e.preventDefault();
        const d = Object.fromEntries(new FormData(f));
        if (await this._run("#fmsg", () => this._call("add_ticket", { ...d, draws: Number(d.draws), fee: Number(d.fee) }), "Schein gespeichert.")) f.numbers.value = "";
      };
    }
    _pick(n, max) {
      const s = new Set(), lim = 256 - (256 % max);
      while (s.size < n) { const x = crypto.getRandomValues(new Uint8Array(1))[0]; if (x < lim) s.add((x % max) + 1); }
      return [...s].sort((a, b) => a - b).join(" ");
    }
    async _call(service, data, ret = true) {
      const r = await this._h.connection.sendMessagePromise({ type: "call_service", domain: DOMAIN, service, service_data: data, return_response: ret });
      return r.response;
    }
    _say(sel, text, err) { const m = this._q(sel); m.textContent = text; m.classList.toggle("err", !!err); }
    async _run(sel, fn, ok) {
      this._say(sel, "Einen Moment …");
      try { const r = await fn(); this._say(sel, ok); return r || true; }
      catch (e) { this._say(sel, e.message || "Das hat nicht geklappt.", true); return false; }
    }
  }

  class Card extends Base {
    setConfig(c) { this._c = c || {}; this._sig = null; if (this.shadowRoot) this.shadowRoot.innerHTML = ""; }
    static getStubConfig() { return { show_form: true }; }
    static getConfigForm() {
      const bool = (name) => ({ name, selector: { boolean: {} } });
      const T = { title: "Titel", play_url: "Link zur Lotto-Seite", show_tickets: "Scheine anzeigen", show_prizes: "Quoten anzeigen", show_sums: "Einsatz, Gewinne und Guthaben anzeigen", show_import: "Schein von der Lotto-Seite holen (Knopf An Home Assistant senden)", show_form: "Schein von Hand eintragen" };
      return { schema: [{ name: "title", selector: { text: {} } }, bool("show_tickets"), bool("show_prizes"), bool("show_sums"), bool("show_import"), bool("show_form"), { name: "play_url", selector: { text: {} } }], computeLabel: (x) => T[x.name] };
    }
    getCardSize() { return 6; }
    _back() { return location.pathname; }
    connectedCallback() {
      this._onHash = () => { if (this.shadowRoot && this._q("#bm")) this._takeHash(); };
      window.addEventListener("hashchange", this._onHash);
      this._onHash();
    }
    disconnectedCallback() { window.removeEventListener("hashchange", this._onHash); }
    set hass(h) {
      this._h = h;
      const c = this._c || (this._c = {}), sig = signature(h);
      if (!this.shadowRoot) this.attachShadow({ mode: "open" });
      if (!this._q("#view")) {
        this.shadowRoot.innerHTML = `<style>${CSS} ha-card{display:block;padding:16px} .foot{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}</style><ha-card><h2>${esc(c.title || "Eurojackpot")}</h2><div id="view"></div>
          ${c.show_import === false ? "" : `<div class="msg" id="bmsg" role="status"></div><div id="prev" hidden style="margin-top:12px;border-top:1px solid var(--divider-color);padding-top:14px"></div><details id="imp" style="margin-top:12px;border-top:1px solid var(--divider-color);padding-top:8px"><summary><strong>Schein von <span class="land"></span> holen</strong></summary><div style="padding-top:8px">${IMPORT}</div></details>`}
          ${c.show_form === false ? "" : `<details id="entry" style="margin-top:12px;border-top:1px solid var(--divider-color);padding-top:8px"><summary><strong>Schein von Hand eintragen</strong></summary>${FORM}</details>`}
          <div class="foot"><a class="btn plain" href="/eurojackpot">Alle Scheine</a><a class="btn plain" id="play" target="_blank" rel="noopener">Zur Lotto-Seite</a></div></ha-card>`;
        if (this._q("#bm")) this._import();
        if (this._q("#form")) this._form();
        this._sig = null;
        this._applyLand();
        if (this._q("#bm") && this.isConnected) this._takeHash();
      }
      this._applyLand();
      if (sig === this._sig) return;
      this._sig = sig;
      const open = [...this._q("#view").querySelectorAll("details")].map((d) => d.open);
      this._q("#view").innerHTML = overview(h, { active: true, tickets: c.show_tickets, prizes: c.show_prizes, sums: c.show_sums });
      const now = [...this._q("#view").querySelectorAll("details")];
      if (now.length === open.length) now.forEach((d, i) => { d.open = d.open || open[i]; });
    }
  }

  class Panel extends Base {
    set hass(h) {
      this._h = h;
      if (!this.shadowRoot) this._init();
      this._applyLand();
      const menu = this.shadowRoot.querySelector("ha-menu-button");
      if (menu) { menu.hass = h; menu.narrow = this._narrow; }
      const sig = signature(h);
      if (sig !== this._sig) { this._sig = sig; this._q("#view").innerHTML = overview(h, { del: true }); }
    }
    set panel(p) { this._p = p; this._manual(); }
    _manual() { if (this.shadowRoot) this._q("#manual").hidden = !this._p?.config?.show_form; }
    set narrow(n) { this._narrow = n; const m = this.shadowRoot?.querySelector("ha-menu-button"); if (m) m.narrow = n; }
    _init() {
      this.attachShadow({ mode: "open" }).innerHTML = `<style>${CSS}
        :host{min-height:100vh;background:var(--primary-background-color)}
        header{display:flex;align-items:center;gap:8px;height:var(--header-height,56px);padding:0 12px;background:var(--app-header-background-color,var(--primary-color));color:var(--app-header-text-color,#fff);font-size:1.25rem}
        main{max-width:860px;margin:0 auto;padding:16px;display:grid;gap:16px}
        section[hidden]{display:none} section{background:var(--card-background-color);border-radius:12px;padding:20px;border:1px solid var(--divider-color)}
       
      </style><header><ha-menu-button></ha-menu-button><span>Eurojackpot</span></header><main>
        <div class="msg" id="bmsg" role="status" style="margin:0"></div><section id="prev" hidden></section><section id="view"></section>
        <section><h2>Schein von <span class="land"></span> holen</h2>${IMPORT}</section>
        <section id="manual" hidden><h2>Schein von Hand eintragen</h2>${FORM}</section></main>`;
      this._import();
      this._form();
      this._manual();
      this._q("#view").onclick = (e) => {
        const b = e.target.closest("[data-del]");
        if (!b) return;
        if (b.dataset.sure) this._run("#imsg", () => this._call("delete_ticket", { ticket_id: b.dataset.del }, false), "Schein gelöscht.");
        else { b.dataset.sure = 1; b.textContent = `„${b.dataset.name}“ wirklich löschen?`; }
      };
      this._hash = () => {
        // Nach dem Wechsel zum Dashboard gehört der Import der Karte, auch wenn diese Seite noch kurz bestehen bleibt.
        if (!location.hash.startsWith("#import=") || !/^\/eurojackpot\/?$/.test(location.pathname)) return;
        const back = takeBack();
        if (!back) { this._takeHash(); return; }
        history.replaceState(null, "", back + location.hash);
        window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: true } }));
      };
      window.addEventListener("hashchange", this._hash);
      this._hash();
    }
    connectedCallback() { if (this._hash) { window.addEventListener("hashchange", this._hash); this._hash(); } }
    disconnectedCallback() { window.removeEventListener("hashchange", this._hash); }
  }
  // Home Assistant ersetzt beim Start das Verzeichnis der Elemente. Wer sich vorher einträgt, geht verloren.
  const register = () => {
    if (!customElements.get("eurojackpot-de-panel")) customElements.define("eurojackpot-de-panel", Panel);
    if (!customElements.get("eurojackpot-de-card")) customElements.define("eurojackpot-de-card", Card);
  };
  if (customElements.get("home-assistant") || !document.querySelector("home-assistant")) register();
  else customElements.whenDefined("home-assistant").then(register);
  (window.customCards = window.customCards || []).push({ type: "eurojackpot-de-card", name: "Eurojackpot", description: "Jackpot, Gewinnzahlen, Quoten, eigene Scheine und Eingabe von Hand", preview: true });
})();

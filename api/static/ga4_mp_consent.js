(function () {
  'use strict';
  const pageContext = typeof window.CDE_GA4_PAGE_CONTEXT === 'string' ? window.CDE_GA4_PAGE_CONTEXT : null;
  let timer = null, engagementTimer = null, generation = 0, active = false, channel = null, clientId = null;
  const pending = new Set();
  const button = document.createElement('button');
  button.type = 'button'; button.setAttribute('aria-expanded', 'false'); button.setAttribute('aria-controls', 'cde-main-analytics-panel');
  const panel = document.createElement('section'); panel.hidden = true;
  panel.id = 'cde-main-analytics-panel'; panel.setAttribute('role', 'region'); panel.setAttribute('aria-label', 'Analytics preferences');
  const text = document.createElement('p');
  const status = document.createElement('p'); status.setAttribute('role', 'status');
  const label = document.createElement('label'), check = document.createElement('input'), labelText = document.createElement('span');
  check.type = 'checkbox'; label.append(check, labelText);
  const accept = document.createElement('button'); accept.type = 'button';
  const reject = document.createElement('button'); reject.type = 'button';
  const privacy = document.createElement('a'); privacy.href = '/privacy';
  const descriptions = {
    en:'With your permission, CDE sends a fixed page category and, where applicable, a ten-second visible-use event to Google Analytics using a random identifier for this page only. It does not send page content, direct identifiers, search terms or language selection. Google receives the derived pseudonymous analytics identifier described in the privacy notice for this page only. You may decline or withdraw. See the privacy notice for details.',
    ga:'Le do chead, seolann CDE catagóir sheasta leathanaigh agus, nuair is infheidhme, imeacht úsáide infheicthe deich soicind chuig Google Analytics, agus aitheantóir randamach á úsáid don leathanach seo amháin. Ní sheolann sé ábhar leathanaigh, aitheantóirí díreacha, téarmaí cuardaigh ná roghnú teanga. Faigheann Google an t-aitheantóir anailíse bréagainm díorthaithe a thuairiscítear san fhógra príobháideachais don leathanach seo amháin. Is féidir leat diúltú nó do chead a tharraingt siar. Féach an fógra príobháideachais le haghaidh sonraí.',
    fr:'Avec votre autorisation, CDE envoie à Google Analytics une catégorie de page fixe et, le cas échéant, un événement d’utilisation visible après dix secondes, au moyen d’un identifiant aléatoire pour cette page uniquement. Il n’envoie ni le contenu de la page, ni identifiants directs, ni termes de recherche, ni sélection de langue. Google reçoit l’identifiant d’analyse pseudonyme dérivé décrit dans la notice de confidentialité pour cette page uniquement. Vous pouvez refuser ou retirer votre accord. Consultez la notice de confidentialité pour plus de détails.',
    de:'Mit Ihrer Einwilligung sendet CDE eine feste Seitenkategorie und, soweit zutreffend, nach zehn Sekunden sichtbarer Nutzung ein Ereignis an Google Analytics; hierfür wird eine zufällige Kennung nur für diese Seite verwendet. Es sendet weder Seiteninhalt noch direkte Kennungen, Suchbegriffe oder Sprachauswahl. Google erhält die im Datenschutzhinweis beschriebene abgeleitete pseudonyme Analysekennung nur für diese Seite. Sie können ablehnen oder widerrufen. Weitere Angaben stehen im Datenschutzhinweis.',
    es:'Con su permiso, CDE envía a Google Analytics una categoría de página fija y, cuando corresponda, un evento de uso visible después de diez segundos, utilizando un identificador aleatorio solo para esta página. No envía contenido de la página, identificadores directos, términos de búsqueda ni selección de idioma. Google recibe el identificador analítico seudónimo derivado descrito en el aviso de privacidad solo para esta página. Puede rechazar o retirar el consentimiento. Consulte el aviso de privacidad para más detalles.',
    pl:'Za Twoją zgodą CDE przesyła do Google Analytics stałą kategorię strony oraz, w stosownych przypadkach, zdarzenie widocznego użycia po dziesięciu sekundach, używając losowego identyfikatora tylko dla tej strony. Nie przesyła treści strony, bezpośrednich identyfikatorów, wyszukiwanych haseł ani wyboru języka. Google otrzymuje opisany w informacji o prywatności pochodny pseudonimowy identyfikator analityczny tylko dla tej strony. Możesz odmówić lub wycofać zgodę. Zobacz informację o prywatności, aby poznać szczegóły.',
    ro:'Cu acordul dvs., CDE trimite către Google Analytics o categorie fixă a paginii și, după caz, un eveniment de utilizare vizibilă după zece secunde, folosind un identificator aleatoriu numai pentru această pagină. Nu trimite conținutul paginii, identificatori direcți, termeni de căutare sau selecția limbii. Google primește identificatorul analitic pseudonim derivat descris în notificarea de confidențialitate numai pentru această pagină. Puteți refuza sau retrage acordul. Consultați notificarea de confidențialitate pentru detalii.',
    uk:'За вашою згодою CDE надсилає до Google Analytics фіксовану категорію сторінки та, де це застосовно, подію видимого використання через десять секунд, використовуючи випадковий ідентифікатор лише для цієї сторінки. Він не надсилає вміст сторінки, прямі ідентифікатори, пошукові терміни чи вибір мови. Google отримує похідний псевдонімний аналітичний ідентифікатор, описаний у повідомленні про приватність, лише для цієї сторінки. Ви можете відмовитися або відкликати згоду. Ознайомтеся з повідомленням про приватність для отримання деталей.'
  };
  function translate() {
    const all = window.CDE_I18N && window.CDE_I18N.TRANSLATIONS;
    const catalog = all && (all[document.documentElement.lang] || all.en) || {};
    button.textContent = catalog.analytics_preferences || 'Privacy preferences';
    panel.setAttribute('aria-label', catalog.analytics_preferences_label || 'Optional analytics preferences');
    text.textContent = descriptions[document.documentElement.lang] || descriptions.en;
    labelText.textContent = catalog.analytics_ga_choice || 'Traffic measurement (Google Analytics)';
    accept.textContent = catalog.analytics_save_choices || 'Save analytics choices';
    reject.textContent = catalog.analytics_decline_both || 'Decline both';
    privacy.textContent = catalog.analytics_privacy_notice || 'Read the privacy notice';
  }
  translate(); document.addEventListener('cde-i18n-applied', translate);
  panel.append(text, label, accept, reject, privacy, status); document.body.append(button, panel);
  function stop() {
    active = false; generation++; clientId = null;
    if (timer !== null) clearInterval(timer); timer = null;
    if (engagementTimer !== null) clearTimeout(engagementTimer); engagementTimer = null;
    pending.forEach(c => c.abort()); pending.clear();
  }
  function sourceClass() {
    try {
      if (!document.referrer) return 'direct_or_unknown';
      const u = new URL(document.referrer), h = u.hostname.toLowerCase();
      if (u.origin === location.origin) return 'direct_or_unknown';
      const search = ['google.com','google.ie','bing.com','duckduckgo.com'];
      return search.some(s => h === s || h.endsWith('.' + s)) ? 'search' : 'external';
    } catch (_) { return 'direct_or_unknown'; }
  }
  function pageEligible() {
    return location.origin === 'https://civicdecisionengine.ie' &&
      !!pageContext && !location.search && !location.hash;
  }
  async function send(event, epoch) {
    if (!active || !clientId || epoch !== generation || document.hidden || !pageEligible()) { stop(); return; }
    const c = new AbortController(); pending.add(c);
    try {
      const response = await fetch('/_public-analytics-event', {method:'POST', credentials:'same-origin', cache:'no-store',
        redirect:'error', referrerPolicy:'no-referrer', headers:{'Content-Type':'application/json'}, signal:c.signal,
        body:JSON.stringify({client_id:clientId,event,source:sourceClass(),consent:true,context:pageContext})});
      if (!response.ok && epoch === generation) stop();
    } catch (_) { if (epoch === generation) stop(); } finally { pending.delete(c); }
  }
  async function allowed() {
    try {
      const c = new AbortController(), t = setTimeout(() => c.abort(), 2000);
      try {
        if (!pageEligible()) return false;
        const r = await fetch('/_public-analytics-status', {cache:'no-store', credentials:'same-origin', redirect:'error', referrerPolicy:'no-referrer', headers:{'X-CDE-Analytics-Context':pageContext || ''}, signal:c.signal});
        return r.ok && (await r.json()).enabled === true;
      } finally { clearTimeout(t); }
    } catch (_) { return false; }
  }
  function hidePanel() { panel.hidden = true; button.setAttribute('aria-expanded', 'false'); button.focus(); }
  button.addEventListener('click', () => { check.checked = active; panel.hidden = !panel.hidden; button.setAttribute('aria-expanded', String(!panel.hidden)); if (!panel.hidden) check.focus(); });
  try { channel = new BroadcastChannel('cde_main_analytics_consent'); channel.onmessage = e => { if (e.data === 'withdraw') stop(); }; } catch (_) {}
  reject.addEventListener('click', () => { if (channel) { try { channel.postMessage('withdraw'); } catch (_) {} } stop(); hidePanel(); });
  accept.addEventListener('click', async () => {
    if (!check.checked) { if (channel) { try { channel.postMessage('withdraw'); } catch (_) {} } stop(); hidePanel(); return; }
    if (active) { hidePanel(); return; }
    const epoch = ++generation;
    if (!(await allowed()) || epoch !== generation || document.hidden) {
      const all = window.CDE_I18N && window.CDE_I18N.TRANSLATIONS;
      const catalog = all && (all[document.documentElement.lang] || all.en) || {};
      status.textContent = catalog.analytics_provider_disabled || 'Analytics is unavailable.';
      return;
    }
    try {
      const parts = new Uint32Array(2); crypto.getRandomValues(parts);
      clientId = String(parts[0] + 1) + '.' + String(parts[1] + 1);
    } catch (_) { stop(); status.textContent = 'Analytics is unavailable.'; return; }
    active = true; hidePanel(); void send('page_view', epoch);
    engagementTimer = setTimeout(() => { if (active && epoch === generation) void send('information_engagement', epoch); }, 10000);
    timer = setInterval(async () => { if (!(await allowed()) && epoch === generation) stop(); }, 5000);
  });
  document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); });
  // Stop immediately on a focus transition as well as checking session state.
  // This reduces overlap but is not a substitute for a coordinated login gate.
  window.addEventListener('blur', stop);
  window.addEventListener('pagehide', stop);
})();

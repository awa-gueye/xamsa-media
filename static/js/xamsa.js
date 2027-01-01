(function () {
  'use strict';
  var reduce = matchMedia('(prefers-reduced-motion:reduce)').matches;

  // ---- Apparitions au defilement ----
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
  }, { threshold: 0.12 });
  document.querySelectorAll('.reveal').forEach(function (el, i) { el.style.transitionDelay = ((i % 3) * 80) + 'ms'; io.observe(el); });

  // ---- Messages flash : disparaissent tout seuls au bout de ~4 s ----
  document.querySelectorAll('.flash .flash-item').forEach(function (m) {
    m.addEventListener('click', function () { m.classList.add('gone'); });
    setTimeout(function () { m.classList.add('gone'); }, 4000);
    // Retire l'element du DOM une fois l'animation de sortie terminee.
    m.addEventListener('transitionend', function () {
      if (m.classList.contains('gone') && m.parentNode) { m.parentNode.removeChild(m); }
    });
  });

  // ---- Menu mobile (panneau lateral 80%, voile cliquable pour fermer) ----
  var burger = document.getElementById('burger'), mnav = document.getElementById('mobileNav'),
      mnavBack = document.getElementById('mnavBackdrop');
  if (burger && mnav) {
    function ouvrirMenu() { mnav.classList.add('open'); if (mnavBack) mnavBack.classList.add('on'); }
    function fermerMenu() { mnav.classList.remove('open'); if (mnavBack) mnavBack.classList.remove('on'); }
    burger.onclick = ouvrirMenu;
    var closeBtn = document.getElementById('closeNav');
    if (closeBtn) closeBtn.onclick = fermerMenu;
    if (mnavBack) mnavBack.onclick = fermerMenu;
    mnav.querySelectorAll('a').forEach(function (a) { a.onclick = fermerMenu; });
  }

  // ---- Recherche ----
  var sBtn = document.getElementById('searchBtn'), sOv = document.getElementById('searchOverlay'), sInput = document.getElementById('searchInput');
  if (sBtn && sOv) {
    function openSearch() { sOv.classList.add('open'); setTimeout(function () { sInput.focus(); }, 60); }
    function closeSearch() { sOv.classList.remove('open'); }
    sBtn.onclick = openSearch;
    document.getElementById('searchClose').onclick = closeSearch;
    sOv.addEventListener('click', function (e) { if (e.target === sOv) closeSearch(); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeSearch(); });
  }

  // ---- Menus deroulants au clic (support tactile, en plus du survol) ----
  document.querySelectorAll('.navpill .navitem .chev').forEach(function (ch) {
    ch.addEventListener('click', function (e) {
      e.preventDefault(); e.stopPropagation();
      var it = ch.closest('.navitem');
      document.querySelectorAll('.navitem.open').forEach(function (o) { if (o !== it) o.classList.remove('open'); });
      it.classList.toggle('open');
    });
  });
  document.addEventListener('click', function () { document.querySelectorAll('.navitem.open').forEach(function (o) { o.classList.remove('open'); }); });

  // ---- Mur de la presse (defile en direct ; le hero reste une seule publication Xamsa) ----
  var track = document.getElementById('track');

  function esc(t) { var d = document.createElement('div'); d.textContent = t || ''; return d.innerHTML; }
  function buildWall(items) {
    if (!track || !items.length) return;
    var one = items.map(function (it) {
      var ext = it.externe !== false;            // Xamsa Média (interne) : même onglet
      var tgt = ext ? ' target="_blank" rel="noopener"' : '';
      var cls = 'une' + (ext ? '' : ' une-xamsa');
      return '<a class="' + cls + '" href="' + it.url + '"' + tgt + '><div class="thumb">' + (it.image ? '<img src="' + it.image + '" alt="" loading="lazy" onerror="this.remove()">' : '') + '</div><div class="body"><div class="src">' + esc(it.source) + '<span class="cat">' + esc(it.datetime) + '</span></div><div class="hl">' + esc(it.titre) + '</div></div></a>';
    }).join('');
    track.innerHTML = one + one;
  }

  if (track && track.children.length) { track.innerHTML = track.innerHTML + track.innerHTML; }

  // ---- Carrousel hero : 4 publications Xamsa, defilement auto (fondu) ----
  (function () {
    var car = document.getElementById('hlCarousel');
    if (!car) return;
    var slides = [].slice.call(car.querySelectorAll('.hl-slide'));
    var dots = [].slice.call(document.querySelectorAll('#hlDots button'));
    if (slides.length < 2) return;
    var cur = 0, timer;
    function show(n) {
      cur = (n + slides.length) % slides.length;
      slides.forEach(function (s, i) { s.classList.toggle('on', i === cur); });
      dots.forEach(function (d, i) { d.classList.toggle('on', i === cur); });
    }
    /* Le carrousel tourne meme en mode "reduire les animations" : c'est une
       navigation entre publications, pas un effet decoratif. */
    function auto() { clearInterval(timer); timer = setInterval(function () { show(cur + 1); }, 5500); }
    dots.forEach(function (d) {
      d.addEventListener('click', function (e) { e.preventDefault(); show(+d.dataset.i); auto(); });
    });
    auto();
  })();

  // ---- Mur de la presse : defilement auto (rAF) + fleches gauche/droite ----
  // Le mur continue a bouger meme si l'OS demande "reduire les animations" :
  // c'est un element fonctionnel (flux d'actualite), pas une animation decorative.
  var marquee = document.querySelector('.marquee');
  var wallPaused = false, wallResumeTimer, wallLast = 0;
  function wallLoop(ts) {
    var dt = wallLast ? ts - wallLast : 0;
    wallLast = ts;
    if (marquee && track && !wallPaused && dt > 0 && dt < 120) {
      marquee.scrollLeft += 0.055 * dt;                 // ~55 px/s, vitesse constante
      var moitie = track.scrollWidth / 2;               // contenu duplique : boucle a la moitie
      if (moitie > 0 && marquee.scrollLeft >= moitie) marquee.scrollLeft -= moitie;
    }
    requestAnimationFrame(wallLoop);
  }
  function wallPause() { wallPaused = true; clearTimeout(wallResumeTimer); }
  function wallResume(delai) { clearTimeout(wallResumeTimer); wallResumeTimer = setTimeout(function () { wallPaused = false; }, delai || 0); }
  if (marquee && track) {
    // Pause au survol UNIQUEMENT avec une vraie souris : sur ecran tactile,
    // mouseenter se declenche au toucher mais mouseleave jamais -> resterait bloque.
    if (window.matchMedia && window.matchMedia('(hover:hover)').matches) {
      marquee.addEventListener('mouseenter', wallPause);
      marquee.addEventListener('mouseleave', function () { wallResume(300); });
    }
    marquee.addEventListener('touchstart', wallPause, { passive: true });
    marquee.addEventListener('touchend', function () { wallResume(2000); });
    marquee.addEventListener('wheel', function () { wallPause(); wallResume(2000); }, { passive: true });
    requestAnimationFrame(wallLoop);
    var pas = function () { var c = marquee.querySelector('.une'); return c ? c.offsetWidth + 16 : 240; };
    // Defilement fluide fait main (scrollBy 'smooth' n'est pas fiable partout).
    function wallVers(cible) {
      wallPause();
      var depart = marquee.scrollLeft, dist = cible - depart, t0 = null, duree = 380;
      function anim(ts) {
        if (t0 === null) t0 = ts;
        var p = Math.min(1, (ts - t0) / duree);
        marquee.scrollLeft = depart + dist * (0.5 - 0.5 * Math.cos(Math.PI * p));
        if (p < 1) requestAnimationFrame(anim); else wallResume(3500);
      }
      requestAnimationFrame(anim);
    }
    var prev = document.getElementById('wallPrev'), next = document.getElementById('wallNext');
    if (prev) prev.onclick = function () { wallVers(marquee.scrollLeft - pas() * 2); };
    if (next) next.onclick = function () { wallVers(marquee.scrollLeft + pas() * 2); };
  }

  // Rafraichissement en direct toutes les 45 s.
  function poll() {
    fetch('/api/latest/').then(function (r) { return r.json(); }).then(function (d) {
      if (d.items && d.items.length) { buildWall(d.items); }
    }).catch(function () {});
  }
  if (track) { setInterval(poll, 30000); }

  // ---- Editeur de texte enrichi (page Publier) ----
  (function () {
    var editor = document.getElementById('richEditor');
    var toolbar = document.getElementById('richToolbar');
    var source = document.querySelector('.rich-source');
    if (!editor || !source || !toolbar) return;
    // Amelioration progressive : sans JS, le textarea reste utilisable.
    source.style.display = 'none';
    if (source.value.trim()) editor.innerHTML = source.value;
    try { document.execCommand('styleWithCSS', false, false); } catch (e) {}
    try { document.execCommand('defaultParagraphSeparator', false, 'p'); } catch (e) {}

    function sync() { source.value = editor.innerHTML === '<br>' ? '' : editor.innerHTML; }
    editor.addEventListener('input', sync);
    editor.addEventListener('blur', sync);

    toolbar.addEventListener('click', function (e) {
      var btn = e.target.closest('button'); if (!btn) return;
      e.preventDefault(); editor.focus();
      if (btn.dataset.cmd) {
        document.execCommand(btn.dataset.cmd, false, null);
      } else if (btn.dataset.block) {
        // Bascule le bloc (titre/citation) ou revient au paragraphe.
        var tag = btn.dataset.block;
        var cur = (document.queryCommandValue('formatBlock') || '').toLowerCase();
        document.execCommand('formatBlock', false, (cur === tag) ? 'p' : tag);
      } else if (btn.dataset.link) {
        // Recupere la selection actuelle (texte en surbrillance).
        var sel = window.getSelection();
        var texteChoisi = sel && sel.rangeCount && !sel.isCollapsed ? sel.toString() : '';
        if (!texteChoisi) {
          alert("Selectionnez d'abord le mot ou le groupe de mots que vous voulez rendre cliquable, puis cliquez sur le bouton Lien.");
          return;
        }
        var url = window.prompt(
          'Collez l\'adresse (URL) a ouvrir quand on clique sur "' + texteChoisi + '" :',
          'https://');
        if (url && url.trim() && url.trim() !== 'https://') {
          // createLink transforme la selection en <a href="url">texte</a>.
          document.execCommand('createLink', false, url.trim());
        }
      }
      sync();
    });
    // Securite : synchronise une derniere fois avant l'envoi du formulaire.
    var form = editor.closest('form');
    if (form) form.addEventListener('submit', sync);
  })();

  // ---- Champs mot de passe : petit oeil pour voir/cacher le texte saisi ----
  (function () {
    document.querySelectorAll('input[type="password"]').forEach(function (inp) {
      if (inp.dataset.pwdWrapped) return;
      inp.dataset.pwdWrapped = '1';
      var wrap = document.createElement('div');
      wrap.className = 'pwd-wrap';
      inp.parentNode.insertBefore(wrap, inp);
      wrap.appendChild(inp);
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'pwd-toggle';
      btn.setAttribute('aria-label', 'Afficher le mot de passe');
      btn.innerHTML = '<svg class="icon pwd-eye" viewBox="0 0 24 24"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8Z"/><circle cx="12" cy="12" r="3"/></svg><svg class="icon pwd-eye-off" viewBox="0 0 24 24" style="display:none"><path d="m1 1 22 22M10.6 10.6a3 3 0 0 0 4.2 4.2M9.4 5.2A11 11 0 0 1 12 5c7 0 11 7 11 7a20 20 0 0 1-3.2 4.1M6.6 6.6A20 20 0 0 0 1 12s4 7 11 7a11 11 0 0 0 4.6-1"/></svg>';
      wrap.appendChild(btn);
      btn.addEventListener('click', function () {
        var montre = inp.type === 'password';
        inp.type = montre ? 'text' : 'password';
        btn.querySelector('.pwd-eye').style.display = montre ? 'none' : '';
        btn.querySelector('.pwd-eye-off').style.display = montre ? '' : 'none';
        btn.setAttribute('aria-label', montre ? 'Cacher le mot de passe' : 'Afficher le mot de passe');
      });
    });
  })();

  // ---- Bascule thème clair / sombre ----
  (function () {
    var t = document.getElementById('themeToggle');
    if (!t) return;
    t.addEventListener('click', function () {
      var dark = document.documentElement.getAttribute('data-theme') === 'dark';
      var next = dark ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', next);
      try { localStorage.setItem('xamsa-theme', next); } catch (e) {}
    });
  })();

  // ---- Commentaires & reactions (page publication) ----
  (function () {
    function csrf() { var m = document.cookie.match(/csrftoken=([^;]+)/); return m ? m[1] : ''; }
    var jaime = document.getElementById('jaimeBtn');
    if (jaime) {
      jaime.addEventListener('click', function () {
        if (jaime.dataset.login) { window.location = jaime.dataset.login; return; }
        fetch(jaime.dataset.url, { method: 'POST', headers: { 'X-CSRFToken': csrf(), 'X-Requested-With': 'XMLHttpRequest' } })
          .then(function (r) { return r.json(); })
          .then(function (d) { jaime.classList.toggle('on', d.a_aime); var c = document.getElementById('jaimeCount'); if (c) c.textContent = d.total; })
          .catch(function () {});
      });
    }
    var fav = document.getElementById('favBtn');
    if (fav) {
      fav.addEventListener('click', function () {
        if (fav.dataset.login) { window.location = fav.dataset.login; return; }
        fetch(fav.dataset.url, { method: 'POST', headers: { 'X-CSRFToken': csrf(), 'X-Requested-With': 'XMLHttpRequest' } })
          .then(function (r) { return r.json(); })
          .then(function (d) {
            fav.classList.toggle('on', d.favori);
            var l = fav.querySelector('.fav-lbl'); if (l) l.textContent = d.favori ? 'Enregistré' : 'Lire plus tard';
          })
          .catch(function () {});
      });
    }
    document.querySelectorAll('.comm-reply-btn').forEach(function (b) {
      b.addEventListener('click', function () {
        var f = document.getElementById(b.dataset.target);
        if (f) { f.hidden = !f.hidden; if (!f.hidden) { var t = f.querySelector('textarea'); if (t) t.focus(); } }
      });
    });
    // Copier le lien de la publication
    document.querySelectorAll('.share-copy').forEach(function (b) {
      b.addEventListener('click', function () {
        var url = b.dataset.url || window.location.href;
        var done = function () { b.classList.add('ok'); setTimeout(function () { b.classList.remove('ok'); }, 1500); };
        if (navigator.clipboard) { navigator.clipboard.writeText(url).then(done).catch(done); }
        else { var t = document.createElement('textarea'); t.value = url; document.body.appendChild(t); t.select(); try { document.execCommand('copy'); } catch (e) {} t.remove(); done(); }
      });
    });

    // ---- Sélecteur d'emojis pour les commentaires ----
    var EMOJIS = ['😀','😃','😄','😁','😆','😅','😂','🤣','😊','🙂','😉','😍','🥰','😘','😋','😎','🤩','🥳','🤗','🤔','🙌','👏','👍','👎','👌','🙏','💪','🔥','✨','🎉','❤️','🧡','💛','💚','💙','💜','💯','😮','😢','😭','😡','🤯','😱','🙄','😴','🤝','👀','🇸🇳'];
    var panel = null, cible = null;
    function fermerEmoji() { if (panel) { panel.remove(); panel = null; } }
    function insererEmoji(em) {
      if (!cible) return;
      var d = cible.selectionStart == null ? cible.value.length : cible.selectionStart;
      var f = cible.selectionEnd == null ? cible.value.length : cible.selectionEnd;
      cible.value = cible.value.slice(0, d) + em + cible.value.slice(f);
      cible.focus(); cible.selectionStart = cible.selectionEnd = d + em.length;
    }
    document.querySelectorAll('.emoji-trigger').forEach(function (btn) {
      btn.addEventListener('click', function (e) {
        e.stopPropagation();
        var champ = btn.closest('.comm-field');
        cible = champ ? champ.querySelector('textarea') : null;
        if (panel) { fermerEmoji(); return; }
        panel = document.createElement('div'); panel.className = 'emoji-panel';
        EMOJIS.forEach(function (em) {
          var s = document.createElement('button'); s.type = 'button'; s.className = 'emoji-item'; s.textContent = em;
          s.addEventListener('click', function (ev) { ev.stopPropagation(); insererEmoji(em); });
          panel.appendChild(s);
        });
        btn.parentNode.appendChild(panel);
      });
    });
    document.addEventListener('click', function (e) {
      if (panel && !panel.contains(e.target) && !e.target.classList.contains('emoji-trigger')) fermerEmoji();
    });
  })();

  // ---- Chatbot "Looy laaj ?" ----
  var panel = document.getElementById('chatPanel');
  if (!panel) return;
  var ov = document.getElementById('chatOverlay'), cbody = document.getElementById('chatBody'), input = document.getElementById('chatText');
  function openChat() { panel.classList.add('open'); ov.classList.add('open'); panel.setAttribute('aria-hidden', 'false'); input.focus(); }
  function closeChat() { panel.classList.remove('open'); ov.classList.remove('open'); panel.setAttribute('aria-hidden', 'true'); }
  document.getElementById('fab').onclick = openChat;
  document.getElementById('chatClose').onclick = closeChat;
  ov.onclick = closeChat;
  // Lecture vocale de la reponse (synthese vocale du navigateur).
  function speak(text) {
    if (!window.speechSynthesis || !text) return;
    window.speechSynthesis.cancel();
    var u = new SpeechSynthesisUtterance(text); u.lang = 'fr-FR'; u.rate = 1;
    window.speechSynthesis.speak(u);
  }
  function iconBtn(cls, label, svg) {
    var b = document.createElement('button'); b.type = 'button';
    b.className = 'msg-btn ' + cls; b.setAttribute('aria-label', label); b.innerHTML = svg; return b;
  }
  var ICON_EDIT = '<svg class="icon" viewBox="0 0 24 24"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>';
  var ICON_LISTEN = '<svg class="icon" viewBox="0 0 24 24"><path d="M11 5 6 9H2v6h4l5 4V5Z"/><path d="M15.5 8.5a5 5 0 0 1 0 7M19 5a9 9 0 0 1 0 14"/></svg>';

  // turns = source de verite (DOM + historique synchronises).
  var turns = [];
  function addMessage(text, who) {
    var d = document.createElement('div'); d.className = 'msg ' + who;
    var p = document.createElement('p'); p.style.whiteSpace = 'pre-wrap'; p.textContent = text;
    d.appendChild(p);
    var act = document.createElement('div'); act.className = 'msg-actions';
    var turn = { role: who, texte: text, el: d };
    if (who === 'me') {
      var edit = iconBtn('edit', 'Modifier ce message', ICON_EDIT);
      edit.onclick = function () { editFrom(turn); };
      act.appendChild(edit);
    } else {
      var listen = iconBtn('listen', 'Ecouter la reponse', ICON_LISTEN);
      listen.onclick = function () { speak(text); };
      act.appendChild(listen);
    }
    d.appendChild(act);
    cbody.appendChild(d); cbody.scrollTop = cbody.scrollHeight;
    turns.push(turn);
    return d;
  }
  // Modifier un message deja envoye : on le remet dans le champ et on retire
  // ce message ainsi que tout ce qui suit (question + reponses), pour regenerer.
  function editFrom(turn) {
    var i = turns.indexOf(turn); if (i < 0) return;
    if (window.speechSynthesis) window.speechSynthesis.cancel();
    input.value = turn.texte;
    while (turns.length > i) { var last = turns.pop(); if (last.el) last.el.remove(); }
    input.focus();
  }
  function historique() {
    return turns.map(function (t) { return { role: t.role === 'me' ? 'user' : 'bot', texte: t.texte }; });
  }
  function esc(s) { var d = document.createElement('div'); d.textContent = s == null ? '' : s; return d.innerHTML; }
  // Bloc « Sources -> dates -> liens -> niveau de confiance » sous une reponse.
  function renderSources(el, data) {
    var sources = data.sources || [], conf = data.confiance;
    if ((!sources.length) && !conf) return;
    var box = document.createElement('div'); box.className = 'msg-sources';
    if (sources.length) {
      var h = document.createElement('div'); h.className = 'src-title'; h.textContent = 'Sources'; box.appendChild(h);
      var ul = document.createElement('ul'); ul.className = 'src-list';
      sources.forEach(function (s) {
        var li = document.createElement('li');
        var meta = s.origine ? esc(s.origine) : '';
        if (s.date) meta += (meta ? ' &middot; ' : '') + esc(s.date);
        li.innerHTML = (meta ? '<span class="src-meta">' + meta + '</span>' : '') +
          '<a href="' + esc(s.url) + '" target="_blank" rel="noopener">' + esc(s.titre || s.url) + '</a>';
        ul.appendChild(li);
      });
      box.appendChild(ul);
    }
    if (conf && conf.niveau) {
      var lvl = conf.niveau.toLowerCase();
      var cls = lvl.indexOf('lev') >= 0 ? 'high' : (lvl.indexOf('oy') >= 0 ? 'mid' : 'low');
      var c = document.createElement('div'); c.className = 'conf-badge ' + cls;
      c.innerHTML = '<b>Niveau de confiance : ' + esc(conf.niveau) + '</b>' +
        (conf.note ? '<span>' + esc(conf.note) + '</span>' : '');
      box.appendChild(c);
    }
    el.appendChild(box); cbody.scrollTop = cbody.scrollHeight;
  }
  function ask(q) {
    var prev = historique().slice(-8);   // historique anterieur (avant cette question)
    addMessage(q, 'me');
    var t = document.createElement('div'); t.className = 'msg bot typing'; t.innerHTML = '<span></span><span></span><span></span>';
    cbody.appendChild(t); cbody.scrollTop = cbody.scrollHeight;
    var _tok = (document.cookie.match(/csrftoken=([^;]+)/) || [])[1] || '';
    fetch('/assistant/ask/', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRFToken': _tok }, body: JSON.stringify({ question: q, historique: prev }) })
      .then(function (r) { return r.json(); }).then(function (data) { t.remove(); addMessage(data.texte || '', 'bot'); })
      .catch(function () { t.remove(); addMessage('Une erreur est survenue. Reessayez.', 'bot'); });
  }
  document.querySelectorAll('.chip').forEach(function (c) { c.onclick = function () { ask(c.textContent.trim()); }; });
  function send() { var v = input.value.trim(); if (v) { ask(v); input.value = ''; } }
  document.getElementById('chatSend').onclick = send;
  input.addEventListener('keydown', function (e) { if (e.key === 'Enter') send(); });

  // ---- Message vocal (reconnaissance vocale du navigateur) ----
  var micBtn = document.getElementById('chatMic');
  var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (micBtn && SR) {
    var recog = new SR(); recog.lang = 'fr-FR'; recog.interimResults = false; recog.maxAlternatives = 1;
    var recording = false;
    recog.onresult = function (e) { input.value = e.results[0][0].transcript; };
    recog.onend = function () { recording = false; micBtn.classList.remove('rec'); var v = input.value.trim(); if (v) { ask(v); input.value = ''; } };
    recog.onerror = function () { recording = false; micBtn.classList.remove('rec'); };
    micBtn.onclick = function () {
      if (recording) { recog.stop(); return; }
      input.value = '';
      try { recog.start(); recording = true; micBtn.classList.add('rec'); } catch (e) { recording = false; }
    };
  } else if (micBtn) {
    micBtn.title = "La saisie vocale n'est pas prise en charge par ce navigateur.";
    micBtn.disabled = true; micBtn.style.opacity = '.45'; micBtn.style.cursor = 'not-allowed';
  }
})();

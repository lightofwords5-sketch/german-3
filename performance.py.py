# ═══════════════════════════════════════════════════════════════════
#  performance.py  —  German Mastery Camp v4.0
#  Speed · Caching · Smooth UI · User Word Writing System
# ═══════════════════════════════════════════════════════════════════
#
#  HOW TO USE IN app.py:
#  ─────────────────────
#  from performance import (
#      init_performance, smooth_css, cached_sheet,
#      page_user_words, debounced_search, lazy_card,
#      show_skeleton, toast, render_progress_ring
#  )
#  init_performance()   # call once at top of app, after set_page_config
#  st.markdown(smooth_css(), unsafe_allow_html=True)

import streamlit as st
import pandas as pd
import json, datetime, time, random, hashlib
from functools import wraps

# ─────────────────────────────────────────────────────────────────
#  1. PERFORMANCE CSS  — GPU-accelerated transitions, will-change,
#     contain, smooth scrolling, optimized repaint layers
# ─────────────────────────────────────────────────────────────────
def smooth_css() -> str:
    return """
<style>
/* ── Smooth scroll everywhere ── */
html { scroll-behavior: smooth; }

/* ── GPU-accelerated cards ── */
.g-card, .dict-card, .day-node, .game-card, .lb-row {
  will-change: transform, opacity;
  contain: layout style;
  transform: translateZ(0);   /* force compositing layer */
  backface-visibility: hidden;
}

/* ── Instant hover response (no layout thrash) ── */
.g-card:hover, .dict-card:hover, .game-card:hover {
  transform: translateY(-2px) translateZ(0);
  transition: transform 120ms cubic-bezier(.25,.46,.45,.94),
              border-color 120ms ease;
}

/* ── Reduce motion for users who prefer it ── */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
}

/* ── Stagger fade-in for card lists ── */
.card-list > *:nth-child(1) { animation-delay: 0ms; }
.card-list > *:nth-child(2) { animation-delay: 50ms; }
.card-list > *:nth-child(3) { animation-delay: 100ms; }
.card-list > *:nth-child(4) { animation-delay: 150ms; }
.card-list > *:nth-child(5) { animation-delay: 200ms; }
@keyframes slideUp {
  from { opacity:0; transform:translateY(10px) translateZ(0); }
  to   { opacity:1; transform:translateY(0)    translateZ(0); }
}
.slide-up { animation: slideUp 200ms cubic-bezier(.25,.46,.45,.94) both; }

/* ── Skeleton loading shimmer ── */
@keyframes shimmer {
  0%   { background-position: -400px 0; }
  100% { background-position:  400px 0; }
}
.skeleton {
  background: linear-gradient(90deg,
    rgba(255,255,255,.04) 25%,
    rgba(255,255,255,.08) 37%,
    rgba(255,255,255,.04) 63%);
  background-size: 400px 100%;
  animation: shimmer 1.2s infinite ease-in-out;
  border-radius: 10px;
}
.skel-title  { height: 28px; width: 60%;  margin-bottom: 10px; }
.skel-line   { height: 14px; width: 100%; margin-bottom: 8px; }
.skel-line.short { width: 40%; }
.skel-img    { height: 140px; width: 100%; margin-bottom: 10px; }

/* ── Toast notification ── */
@keyframes toastIn  { from { opacity:0; transform:translateX(40px); } to { opacity:1; transform:translateX(0); } }
@keyframes toastOut { from { opacity:1; } to { opacity:0; } }
.toast {
  position: fixed; bottom: 24px; right: 24px;
  background: rgba(20,20,30,.95); backdrop-filter: blur(16px);
  border: 1px solid rgba(245,197,24,.35); border-radius: 14px;
  padding: 14px 20px; color: #f5c518; font-weight: 600;
  font-size: .9rem; z-index: 9999; min-width: 200px;
  box-shadow: 0 8px 32px rgba(0,0,0,.5);
  animation: toastIn 250ms ease forwards;
}
.toast.error   { border-color: rgba(204,0,0,.5);   color: #ff9999; }
.toast.success { border-color: rgba(34,197,94,.4);  color: #86efac; }
.toast.info    { border-color: rgba(96,165,250,.4); color: #93c5fd; }

/* ── Progress ring ── */
.progress-ring { transform: rotate(-90deg); }
.progress-ring-track { fill: none; stroke: rgba(255,255,255,.06); }
.progress-ring-fill  { fill: none; stroke: #f5c518;
  stroke-linecap: round; transition: stroke-dashoffset 600ms cubic-bezier(.25,.46,.45,.94); }

/* ── USER WORD EDITOR ── */
.word-editor-wrap {
  background: rgba(255,255,255,.03);
  backdrop-filter: blur(15px);
  border: 1px solid rgba(255,255,255,.08);
  border-radius: 20px; padding: 24px 28px;
  margin-bottom: 16px;
}
.uw-chip {
  display: inline-flex; align-items: center; gap: 6px;
  background: rgba(245,197,24,.08);
  border: 1px solid rgba(245,197,24,.25);
  border-radius: 99px; padding: 4px 14px;
  font-size: .82rem; color: #f5c518;
  margin: 3px; cursor: default; transition: background .15s;
}
.uw-chip:hover { background: rgba(245,197,24,.15); }
.uw-chip .del  { color: #cc0000; cursor: pointer; font-size: .75rem; }

.flashcard-front, .flashcard-back {
  background: rgba(255,255,255,.04);
  backdrop-filter: blur(15px);
  border: 1px solid rgba(245,197,24,.3);
  border-radius: 20px; padding: 40px 32px;
  text-align: center; min-height: 200px;
  display: flex; align-items: center; justify-content: center;
  flex-direction: column;
}
.flashcard-word {
  font-family: 'Playfair Display', serif;
  font-size: 2.6rem; font-weight: 900;
  background: linear-gradient(135deg, #f5c518, #fff);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.flashcard-meaning { font-size: 1.1rem; color: #ccc; margin-top: 12px; }

/* ── Debounce search indicator ── */
.search-loading::after {
  content: ''; display: inline-block;
  width: 10px; height: 10px; border-radius: 50%;
  border: 2px solid rgba(245,197,24,.4);
  border-top-color: #f5c518;
  animation: spin 600ms linear infinite; margin-left: 8px;
}
@keyframes spin { to { transform: rotate(360deg); } }

/* ── Lazy image fade-in ── */
img { opacity: 0; transition: opacity 300ms ease; }
img.loaded, img[src] { opacity: 1; }

/* ── Optimised scrollable list (virtualization hint) ── */
.virtual-list { contain: strict; overflow-y: auto; max-height: 600px; }

/* ── Input smooth focus ring ── */
[data-testid="stTextInput"] input:focus,
[data-testid="stTextArea"] textarea:focus {
  outline: none;
  box-shadow: 0 0 0 2px rgba(245,197,24,.35) !important;
  transition: box-shadow 150ms ease !important;
}

/* ── Button press feedback ── */
.stButton > button:active { transform: scale(.97) translateZ(0) !important; }
</style>

<script>
/* ── Lazy-load images via IntersectionObserver ── */
(function(){
  if(!('IntersectionObserver' in window)) return;
  const io = new IntersectionObserver((entries) => {
    entries.forEach(e => {
      if(e.isIntersecting){
        const img = e.target;
        img.src = img.dataset.src || img.src;
        img.classList.add('loaded');
        io.unobserve(img);
      }
    });
  },{rootMargin:'200px'});
  document.querySelectorAll('img[loading="lazy"]').forEach(img => io.observe(img));
})();

/* ── Smooth anchor scroll ── */
document.querySelectorAll('a[href^="#"]').forEach(a =>
  a.addEventListener('click', e => {
    e.preventDefault();
    document.querySelector(a.getAttribute('href'))
      ?.scrollIntoView({behavior:'smooth'});
  })
);
</script>
"""


# ─────────────────────────────────────────────────────────────────
#  2. INIT  — must call once after set_page_config
# ─────────────────────────────────────────────────────────────────
def init_performance():
    """Initialise session caches and inject performance CSS."""
    _session_defaults = {
        "user_words":        [],   # list of UserWord dicts
        "_cache_sheets":     {},   # {tab: (df, timestamp)}
        "_perf_page_times":  {},
        "_last_search":      "",
        "_search_results":   [],
        "word_quiz_state":   None,
    }
    for k, v in _session_defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


# ─────────────────────────────────────────────────────────────────
#  3. IN-MEMORY SHEET CACHE  (avoid hitting Sheets on every rerun)
# ─────────────────────────────────────────────────────────────────
def cached_sheet(tab: str, loader_fn, ttl: int = 30) -> pd.DataFrame:
    """
    Returns cached DataFrame for `tab`.  Refreshes after `ttl` seconds.
    loader_fn: callable() → pd.DataFrame  (your load_sheet function)
    
    Usage:
        df = cached_sheet("Users", lambda: load_sheet("Users"), ttl=20)
    """
    cache = st.session_state.get("_cache_sheets", {})
    now   = time.time()
    if tab in cache:
        df, ts = cache[tab]
        if now - ts < ttl:
            return df
    df = loader_fn()
    cache[tab] = (df, now)
    st.session_state["_cache_sheets"] = cache
    return df

def invalidate_cache(tab: str = None):
    """Clear one tab or all cached sheets."""
    cache = st.session_state.get("_cache_sheets", {})
    if tab:
        cache.pop(tab, None)
    else:
        cache.clear()
    st.session_state["_cache_sheets"] = cache


# ─────────────────────────────────────────────────────────────────
#  4. DEBOUNCED SEARCH  — avoids re-running on every keystroke
# ─────────────────────────────────────────────────────────────────
def debounced_search(query: str, search_fn, delay_ms: int = 300):
    """
    Returns cached results if query hasn't changed.
    Falls back to fresh search otherwise.
    
    Usage:
        results = debounced_search(query, lambda q: search_dictionary(q))
    """
    last = st.session_state.get("_last_search", "")
    if query == last:
        return st.session_state.get("_search_results", [])
    results = search_fn(query)
    st.session_state["_last_search"]    = query
    st.session_state["_search_results"] = results
    return results


# ─────────────────────────────────────────────────────────────────
#  5. SKELETON LOADER  — shows while data is loading
# ─────────────────────────────────────────────────────────────────
def show_skeleton(rows: int = 3):
    """Render shimmer skeleton cards while real content loads."""
    for _ in range(rows):
        st.markdown("""
        <div style="background:rgba(255,255,255,.03);border:1px solid rgba(255,255,255,.07);
                    border-radius:18px;padding:20px 22px;margin-bottom:12px;">
          <div class="skeleton skel-title"></div>
          <div class="skeleton skel-line"></div>
          <div class="skeleton skel-line short"></div>
          <div class="skeleton skel-img" style="margin-top:10px;"></div>
        </div>""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────
#  6. TOAST NOTIFICATION  — non-blocking status message
# ─────────────────────────────────────────────────────────────────
def toast(message: str, kind: str = "success", duration: int = 3):
    """
    Show a floating toast. kind: 'success' | 'error' | 'info'
    
    Usage:  toast("Word saved! ✅")
            toast("Error saving", kind="error")
    """
    icons = {"success": "✅", "error": "❌", "info": "ℹ️"}
    icon  = icons.get(kind, "")
    st.markdown(f"""
    <div class="toast {kind}" id="toast_{hashlib.md5(message.encode()).hexdigest()[:6]}">
      {icon} {message}
    </div>
    <script>
      setTimeout(() => {{
        const el = document.getElementById('toast_{hashlib.md5(message.encode()).hexdigest()[:6]}');
        if(el) el.style.animation = 'toastOut 300ms ease forwards';
        setTimeout(() => el?.remove(), 350);
      }}, {duration * 1000});
    </script>""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────
#  7. SVG PROGRESS RING
# ─────────────────────────────────────────────────────────────────
def render_progress_ring(value: float, total: float, size: int = 80,
                          label: str = "", color: str = "#f5c518") -> str:
    """Returns HTML for a circular progress ring."""
    pct   = min(value / max(total, 1), 1.0)
    r     = (size - 12) / 2
    circ  = 2 * 3.14159 * r
    dash  = circ * pct
    return f"""
    <div style="display:inline-flex;flex-direction:column;align-items:center;gap:4px;">
      <svg width="{size}" height="{size}" class="progress-ring">
        <circle class="progress-ring-track" cx="{size/2}" cy="{size/2}" r="{r}" stroke-width="6"/>
        <circle class="progress-ring-fill"  cx="{size/2}" cy="{size/2}" r="{r}" stroke-width="6"
          stroke="{color}"
          stroke-dasharray="{circ:.1f}"
          stroke-dashoffset="{circ - dash:.1f}"/>
        <text x="50%" y="50%" dominant-baseline="middle" text-anchor="middle"
              fill="{color}" font-size="{size//5}" font-weight="700">
          {int(pct*100)}%
        </text>
      </svg>
      {f'<div style="font-size:.72rem;color:#777;">{label}</div>' if label else ""}
    </div>"""


# ─────────────────────────────────────────────────────────────────
#  8. LAZY CARD WRAPPER  — renders card only when scrolled into view
# ─────────────────────────────────────────────────────────────────
def lazy_card(html_content: str, card_id: str) -> str:
    """Wraps content in an IntersectionObserver-powered lazy container."""
    return f"""
<div id="lazy_{card_id}" style="min-height:100px;" data-lazy="true">
  <noscript>{html_content}</noscript>
</div>
<script>
(function(){{
  const el = document.getElementById('lazy_{card_id}');
  if(!el) return;
  const io = new IntersectionObserver(entries => {{
    entries.forEach(e => {{
      if(e.isIntersecting){{
        el.innerHTML = {json.dumps(html_content)};
        io.unobserve(el);
      }}
    }});
  }}, {{rootMargin:'150px'}});
  io.observe(el);
}})();
</script>"""


# ─────────────────────────────────────────────────────────────────
#  9. USER WORD SYSTEM  — full CRUD for personal vocabulary
# ─────────────────────────────────────────────────────────────────

class UserWord:
    """A word the user added manually."""
    def __init__(self, german: str, arabic: str = "", english: str = "",
                 example: str = "", notes: str = "", level: str = "Mine"):
        self.id       = hashlib.md5(f"{german}{datetime.datetime.now().isoformat()}".encode()).hexdigest()[:8]
        self.german   = german.strip()
        self.arabic   = arabic.strip()
        self.english  = english.strip()
        self.example  = example.strip()
        self.notes    = notes.strip()
        self.level    = level
        self.added_at = datetime.datetime.now().isoformat()
        self.reviews  = 0
        self.correct  = 0
        self.next_review = datetime.date.today().isoformat()

    def to_dict(self) -> dict:
        return self.__dict__

    @classmethod
    def from_dict(cls, d: dict) -> "UserWord":
        w = cls.__new__(cls)
        w.__dict__.update(d)
        return w

    @property
    def retention(self) -> float:
        return (self.correct / self.reviews) if self.reviews > 0 else 0.0


def _get_words() -> list:
    raw = st.session_state.get("user_words", [])
    return [UserWord.from_dict(w) if isinstance(w, dict) else w for w in raw]

def _save_words(words: list):
    st.session_state["user_words"] = [w.to_dict() if isinstance(w, UserWord) else w for w in words]

def add_user_word(german, arabic="", english="", example="", notes="") -> bool:
    words = _get_words()
    if any(w.german.lower() == german.lower() for w in words):
        return False  # already exists
    words.insert(0, UserWord(german, arabic, english, example, notes))
    _save_words(words)
    return True

def delete_user_word(word_id: str):
    words = [w for w in _get_words() if w.id != word_id]
    _save_words(words)

def record_review(word_id: str, correct: bool):
    words = _get_words()
    for w in words:
        if w.id == word_id:
            w.reviews += 1
            if correct: w.correct += 1
            # Simple SRS: schedule next review
            days = 1 if not correct else min(2 ** w.correct, 30)
            w.next_review = (datetime.date.today() + datetime.timedelta(days=days)).isoformat()
            break
    _save_words(words)

def get_due_words() -> list:
    today = datetime.date.today().isoformat()
    return [w for w in _get_words() if w.next_review <= today]

def export_words_json() -> str:
    return json.dumps([w.to_dict() for w in _get_words()], ensure_ascii=False, indent=2)

def import_words_json(json_str: str) -> int:
    try:
        data  = json.loads(json_str)
        words = _get_words()
        added = 0
        for d in data:
            if not any(w.german.lower() == d.get("german","").lower() for w in words):
                words.append(UserWord.from_dict(d)); added += 1
        _save_words(words); return added
    except Exception: return 0


# ─────────────────────────────────────────────────────────────────
#  10. PAGE: USER WORD EDITOR  — the main writing/practice page
# ─────────────────────────────────────────────────────────────────
def page_user_words():
    """Full page for user to add, view, and practice their own words."""
    st.markdown("# ✍️ My Word List")
    st.markdown("*Add your own German words, meanings, and examples — then practice them.*")
    st.markdown('<div style="height:4px;background:linear-gradient(90deg,#1a1a1a 33%,#cc0000 33% 66%,#f5c518 66%);border-radius:99px;margin-bottom:24px;"></div>', unsafe_allow_html=True)

    words = _get_words()
    due   = get_due_words()

    # ── Stats strip ────────────────────────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("📝 My Words",       len(words))
    c2.metric("🔔 Due for Review", len(due))
    c3.metric("📊 Total Reviews",  sum(w.reviews for w in words))
    c4.metric("✅ Avg Retention",  f"{(sum(w.retention for w in words)/max(len(words),1)*100):.0f}%")

    st.markdown("---")

    # ── Tabs ───────────────────────────────────────────────────────
    t1, t2, t3, t4 = st.tabs(["➕ Add Word", "📋 My List", "🎴 Flashcards", "📤 Import/Export"])

    # ── TAB 1: ADD ─────────────────────────────────────────────────
    with t1:
        st.markdown("### ➕ Add a New Word")
        st.markdown('<div class="word-editor-wrap">', unsafe_allow_html=True)

        col1, col2 = st.columns(2)
        with col1:
            german  = st.text_input("🇩🇪 German word *",       key="uw_de", placeholder="z.B. Heimweh")
            arabic  = st.text_input("🇸🇦 Arabic meaning",       key="uw_ar", placeholder="الشوق للوطن")
            english = st.text_input("🇬🇧 English meaning",      key="uw_en", placeholder="homesickness")
        with col2:
            example = st.text_area("💬 Example sentence (German)", key="uw_ex",
                                   placeholder="Ich habe starkes Heimweh.", height=80)
            notes   = st.text_area("📝 Personal notes",            key="uw_nt",
                                   placeholder="Used when you miss home — deeply emotional.", height=80)

        st.markdown('</div>', unsafe_allow_html=True)

        if german:
            # Live preview
            st.markdown(f"""
            <div style="background:rgba(245,197,24,.04);border:1px solid rgba(245,197,24,.2);
                        border-radius:14px;padding:16px 20px;margin-top:4px;">
              <span style="font-family:'Playfair Display',serif;font-size:1.6rem;color:#f5c518;font-weight:700;">{german}</span>
              {"&nbsp;·&nbsp;<span style='color:#ffb3b3;direction:rtl;'>" + arabic + "</span>" if arabic else ""}
              {"&nbsp;·&nbsp;<span style='color:#86efac;'>" + english + "</span>" if english else ""}
              {"<div style='color:#ccc;font-size:.88rem;margin-top:8px;'>💬 " + example + "</div>" if example else ""}
            </div>""", unsafe_allow_html=True)

        st.markdown('<div style="margin-top:12px;">',unsafe_allow_html=True)
        col_add, col_clear = st.columns([2, 1])
        with col_add:
            st.markdown('<div style="background:linear-gradient(135deg,rgba(245,197,24,.8),rgba(212,160,23,.9));border-radius:10px;">', unsafe_allow_html=True)
            if st.button("💾 Save Word →", key="uw_save", use_container_width=True):
                if not german.strip():
                    st.error("Please enter the German word.")
                elif add_user_word(german, arabic, english, example, notes):
                    toast("Word saved! ✅"); st.rerun()
                else:
                    toast(f"'{german}' already in your list.", kind="info"); st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)
        with col_clear:
            if st.button("Clear", key="uw_clr"):
                for k in ["uw_de","uw_ar","uw_en","uw_ex","uw_nt"]:
                    st.session_state[k] = ""
                st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

        # ── Quick-add bulk mode ───────────────────────────────────
        st.markdown("---")
        st.markdown("#### ⚡ Quick Bulk Add")
        st.markdown("One word per line: `German | Arabic | English`")
        bulk = st.text_area("", height=100, key="uw_bulk",
                            placeholder="Heimweh | الشوق للوطن | homesickness\nFernweh | الشوق للسفر | wanderlust\nSchadenfreude | شماتة | joy at others' misfortune")
        if st.button("➕ Add All", key="uw_bulk_add"):
            added = 0
            for line in bulk.strip().split("\n"):
                parts = [p.strip() for p in line.split("|")]
                if parts and parts[0]:
                    g = parts[0]; a = parts[1] if len(parts)>1 else ""; e = parts[2] if len(parts)>2 else ""
                    if add_user_word(g, a, e): added += 1
            if added: st.success(f"Added {added} words!"); st.rerun()
            else:     st.info("All words already in your list.")

    # ── TAB 2: LIST ────────────────────────────────────────────────
    with t2:
        words = _get_words()
        if not words:
            st.info("No words yet — add some in the ➕ tab!"); return

        # Search filter
        search = st.text_input("🔍 Filter my words", placeholder="Search...", key="uw_search", label_visibility="collapsed")
        filtered = [w for w in words if not search or
                    search.lower() in w.german.lower() or
                    search.lower() in w.arabic.lower() or
                    search.lower() in w.english.lower()]

        # Sort
        sort_by = st.selectbox("Sort by", ["Recently Added","Alphabetical","Due for Review","Lowest Retention"], label_visibility="collapsed")
        today   = datetime.date.today().isoformat()
        if sort_by == "Alphabetical":        filtered = sorted(filtered, key=lambda w: w.german.lower())
        elif sort_by == "Due for Review":    filtered = sorted(filtered, key=lambda w: w.next_review)
        elif sort_by == "Lowest Retention":  filtered = sorted(filtered, key=lambda w: w.retention)

        st.markdown(f"**{len(filtered)} words**")
        st.markdown('<div class="card-list">', unsafe_allow_html=True)

        for w in filtered:
            due_badge = ('<span style="background:#cc0000;color:#fff;border-radius:4px;padding:1px 7px;font-size:.65rem;font-weight:700;margin-left:6px;">DUE</span>'
                         if w.next_review <= today else "")
            ret_color = "#22c55e" if w.retention >= 0.8 else ("#f5c518" if w.retention >= 0.5 else "#cc0000")

            col_card, col_del = st.columns([7, 1])
            with col_card:
                st.markdown(f"""
                <div class="dict-card slide-up">
                  <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:8px;">
                    <div>
                      <span style="font-family:'Playfair Display',serif;font-size:1.5rem;color:#f5c518;font-weight:700;">{w.german}</span>
                      <span style="background:rgba(245,197,24,.1);border:1px solid rgba(245,197,24,.25);border-radius:6px;padding:1px 8px;font-size:.68rem;color:#f5c518;margin-left:8px;">{w.level}</span>
                      {due_badge}
                    </div>
                    <div style="text-align:right;font-size:.72rem;color:#555;">
                      {f'🔄 {w.reviews} reviews · ' if w.reviews else ''}
                      <span style="color:{ret_color};">{w.retention*100:.0f}% retention</span>
                    </div>
                  </div>
                  <div style="display:flex;gap:10px;flex-wrap:wrap;margin:8px 0;">
                    {"<span class='trans-ar'>🇸🇦 " + w.arabic + "</span>" if w.arabic else ""}
                    {"<span class='trans-en'>🇬🇧 " + w.english + "</span>" if w.english else ""}
                  </div>
                  {"<div class='dict-example'><div class='ex-de'>💬 " + w.example + "</div></div>" if w.example else ""}
                  {"<div style='color:#777;font-size:.78rem;margin-top:6px;font-style:italic;'>📝 " + w.notes + "</div>" if w.notes else ""}
                </div>""", unsafe_allow_html=True)
            with col_del:
                if st.button("🗑️", key=f"del_{w.id}", help="Delete"):
                    delete_user_word(w.id); st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)

    # ── TAB 3: FLASHCARDS ─────────────────────────────────────────
    with t3:
        words = _get_words()
        if not words:
            st.info("Add words first!"); return

        mode = st.radio("Practice mode", ["🔔 Due cards only","🎲 All words"],
                        horizontal=True, label_visibility="collapsed")
        pool = get_due_words() if mode == "🔔 Due cards only" else words

        if not pool:
            st.success("🎉 All caught up! No cards due today."); return

        qs = st.session_state.get("word_quiz_state")

        if qs is None or qs.get("pool_len") != len(pool):
            random.shuffle(pool)
            st.session_state["word_quiz_state"] = {
                "pool":     [w.to_dict() for w in pool],
                "pool_len": len(pool),
                "idx":      0,
                "score":    0,
                "revealed": False,
            }
            qs = st.session_state["word_quiz_state"]

        idx   = qs["idx"]
        total = len(qs["pool"])

        if idx >= total:
            earned = qs["score"] * 2
            st.session_state["xp"] = st.session_state.get("xp", 0) + earned
            st.success(f"🎉 Session done! {qs['score']}/{total} correct · +{earned} XP")
            if st.button("Restart", key="fc_restart"):
                st.session_state["word_quiz_state"] = None; st.rerun()
            return

        cw = UserWord.from_dict(qs["pool"][idx])
        st.progress(idx / total)
        st.markdown(f"**Card {idx+1}/{total} · Score {qs['score']}**")

        # Front
        st.markdown(f"""
        <div class="flashcard-front">
          <div class="flashcard-word">{cw.german}</div>
          {"<div style='color:#555;font-size:.82rem;margin-top:6px;font-style:italic;'>" + cw.example + "</div>" if cw.example else ""}
        </div>""", unsafe_allow_html=True)

        if not qs.get("revealed"):
            if st.button("👁 Reveal Answer", key="fc_reveal", use_container_width=True):
                qs["revealed"] = True
                st.session_state["word_quiz_state"] = qs; st.rerun()
        else:
            # Back
            st.markdown(f"""
            <div class="flashcard-back">
              {"<div class='flashcard-meaning' style='direction:rtl;color:#ffb3b3;'>🇸🇦 " + cw.arabic + "</div>" if cw.arabic else ""}
              {"<div class='flashcard-meaning' style='color:#86efac;'>🇬🇧 " + cw.english + "</div>" if cw.english else ""}
              {"<div style='color:#aaa;font-size:.85rem;margin-top:10px;'>📝 " + cw.notes + "</div>" if cw.notes else ""}
            </div>""", unsafe_allow_html=True)

            c1, c2 = st.columns(2)
            with c1:
                if st.button("❌ Didn't know", key="fc_wrong", use_container_width=True):
                    record_review(cw.id, False)
                    qs["idx"]     += 1
                    qs["revealed"] = False
                    st.session_state["word_quiz_state"] = qs; st.rerun()
            with c2:
                st.markdown('<div style="background:linear-gradient(135deg,#16a34a,#166534);border-radius:10px;">', unsafe_allow_html=True)
                if st.button("✅ Knew it! +2 XP", key="fc_right", use_container_width=True):
                    record_review(cw.id, True)
                    qs["score"]   += 1
                    qs["idx"]     += 1
                    qs["revealed"] = False
                    st.session_state["word_quiz_state"] = qs; st.rerun()
                st.markdown('</div>', unsafe_allow_html=True)

    # ── TAB 4: IMPORT/EXPORT ──────────────────────────────────────
    with t4:
        st.markdown("### 📤 Export My Words")
        words = _get_words()
        if words:
            json_str = export_words_json()
            st.download_button(
                label     = "⬇️ Download as JSON",
                data      = json_str,
                file_name = f"my_german_words_{datetime.date.today()}.json",
                mime      = "application/json",
                key       = "uw_export",
            )
            # CSV export too
            df  = pd.DataFrame([{"German":w.german,"Arabic":w.arabic,"English":w.english,
                                  "Example":w.example,"Notes":w.notes,"Reviews":w.reviews,
                                  "Retention":f"{w.retention*100:.0f}%"} for w in words])
            csv = df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label     = "⬇️ Download as CSV",
                data      = csv,
                file_name = f"my_german_words_{datetime.date.today()}.csv",
                mime      = "text/csv",
                key       = "uw_csv",
            )
        else:
            st.info("No words to export yet.")

        st.markdown("---")
        st.markdown("### 📥 Import Words")
        uploaded = st.file_uploader("Upload a JSON file previously exported", type=["json"], key="uw_import")
        if uploaded:
            content = uploaded.read().decode("utf-8")
            if st.button("Import →", key="uw_do_import"):
                added = import_words_json(content)
                st.success(f"Imported {added} new words!"); st.rerun()

        st.markdown("---")
        st.markdown("### 🗑️ Danger Zone")
        if st.button("Clear ALL my words", key="uw_nuke"):
            st.session_state["user_words"] = []
            st.warning("All words deleted."); st.rerun()


# ─────────────────────────────────────────────────────────────────
#  11. PAGE TIMER  — for debugging slow pages
# ─────────────────────────────────────────────────────────────────
def start_timer(page: str):
    st.session_state["_perf_page_times"][page] = time.perf_counter()

def end_timer(page: str) -> float:
    start = st.session_state.get("_perf_page_times", {}).get(page)
    if start:
        ms = (time.perf_counter() - start) * 1000
        return ms
    return 0.0


# ─────────────────────────────────────────────────────────────────
#  12. HOW TO INTEGRATE  (print to console on import)
# ─────────────────────────────────────────────────────────────────
_INTEGRATION_GUIDE = """
╔══════════════════════════════════════════════════════════════════╗
║  performance.py — Integration Guide                             ║
╠══════════════════════════════════════════════════════════════════╣
║                                                                  ║
║  In app.py, add after set_page_config():                        ║
║                                                                  ║
║    from performance import (                                     ║
║        init_performance, smooth_css, cached_sheet,              ║
║        page_user_words, debounced_search,                       ║
║        show_skeleton, toast, render_progress_ring               ║
║    )                                                             ║
║    init_performance()                                            ║
║    st.markdown(smooth_css(), unsafe_allow_html=True)            ║
║                                                                  ║
║  Add "✍️ My Words" to your nav pages dict:                      ║
║    pages["✍️ My Words"] = "user_words"                          ║
║                                                                  ║
║  Add to router:                                                  ║
║    elif pg == "user_words": page_user_words()                   ║
║                                                                  ║
║  Replace load_sheet() calls with:                               ║
║    df = cached_sheet("Users", lambda: load_sheet("Users"))      ║
║                                                                  ║
║  Replace search calls with:                                      ║
║    results = debounced_search(query, search_dictionary)          ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
"""

if __name__ == "__main__":
    print(_INTEGRATION_GUIDE)

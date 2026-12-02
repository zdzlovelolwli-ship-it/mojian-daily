/* 墨见 · 前端逻辑 */
const $ = (s) => document.querySelector(s);

/* ---------- 收藏（localStorage） ---------- */
const FAV_KEY = "mojian_favs";
function getFavs() { try { return JSON.parse(localStorage.getItem(FAV_KEY)) || []; } catch { return []; } }
function saveFavs(f) { localStorage.setItem(FAV_KEY, JSON.stringify(f)); renderFavs(); }
function isFav(id) { return getFavs().some(f => f.id === id); }
function toggleFav(item) {
  let f = getFavs();
  if (f.some(x => x.id === item.id)) f = f.filter(x => x.id !== item.id);
  else f.unshift(item);
  saveFavs(f);
}

/* ---------- 封面 SVG 生成（书本卡片风格） ---------- */
function coverSVG(book) {
  let h = 0; for (const c of book.title) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  const palettes = [["#7a5c3e","#3f3125"],["#39546b","#1f2f3d"],["#5d6b47","#2e3623"],["#6b4757","#33242b"],["#4a5d52","#242d28"]];
  const [c1, c2] = palettes[h % palettes.length];
  const esc = s => s.replace(/&/g,"&amp;").replace(/</g,"&lt;");
  const title = esc(book.title), author = esc(book.author);
  const titleLines = title.length > 6 ? [title.slice(0, Math.ceil(title.length/2)), title.slice(Math.ceil(title.length/2))] : [title];
  const tspans = titleLines.map((t,i)=>`<tspan x="85" dy="${i===0?0:30}">${t}</tspan>`).join("");
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 170 238">
    <defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="${c1}"/><stop offset="1" stop-color="${c2}"/></linearGradient></defs>
    <rect width="170" height="238" fill="url(#g)"/>
    <rect x="12" y="0" width="5" height="238" fill="rgba(0,0,0,.25)"/>
    <rect x="24" y="20" width="122" height="198" fill="none" stroke="rgba(255,255,255,.35)" stroke-width="1"/>
    <text x="85" y="92" text-anchor="middle" fill="#fff" font-size="21" font-family="serif" font-weight="700">${tspans}</text>
    <line x1="55" y1="150" x2="115" y2="150" stroke="rgba(255,255,255,.5)"/>
    <text x="85" y="176" text-anchor="middle" fill="rgba(255,255,255,.85)" font-size="12">${author}</text>
  </svg>`;
}

/* ---------- 渲染 ---------- */
function renderNews(data) {
  const list = $("#news-list");
  list.innerHTML = "";
  data.news.forEach((n, i) => {
    const id = `news:${data.date}:${i}`;
    const el = document.createElement("article");
    el.className = "news-item";
    const titleHTML = n.link
      ? `<a href="${n.link}" target="_blank" rel="noopener">${n.title}</a>` : n.title;
    el.innerHTML = `
      <div class="news-index">${i + 1}</div>
      <div class="news-body">
        <h3>${titleHTML}</h3>
        <p class="news-summary">${n.summary || "（点击来源查看全文）"}</p>
        <div class="news-tags">
          <span class="tag">${n.tag}</span>
          <span>来源：${n.source}</span>
          ${n.link ? `<a href="${n.link}" target="_blank" rel="noopener" style="color:var(--accent)">查看原文 →</a>` : ""}
          <button class="fav-btn ${isFav(id) ? "on" : ""}">★ 收藏</button>
        </div>
      </div>`;
    el.querySelector(".fav-btn").onclick = (e) => {
      toggleFav({ id, type: "新闻", title: n.title, meta: `${n.source} · ${data.date}`, link: n.link });
      e.target.classList.toggle("on");
      e.target.textContent = isFav(id) ? "★ 已收藏" : "★ 收藏";
    };
    list.appendChild(el);
  });
}

function renderBook(data) {
  const b = data.book;
  const id = `book:${data.date}:${b.title}`;
  const card = $("#book-card");
  card.innerHTML = `
    <div class="book-cover">${coverSVG(b)}</div>
    <div class="book-info">
      <h3>${b.title}</h3>
      <div class="book-author">${b.author} · ${b.category}</div>
      <div class="book-block"><b>简介</b><p>${b.intro}</p></div>
      <div class="book-block book-reason"><b>💡 推荐理由</b><p>${b.reason}</p></div>
      <div class="book-actions">
        <button class="btn ${isFav(id) ? "" : "solid"}" id="book-fav">${isFav(id) ? "★ 已收藏" : "★ 收藏这本书"}</button>
        <a class="btn" target="_blank" rel="noopener" href="https://book.douban.com/subject_search?search_text=${encodeURIComponent(b.title)}">去豆瓣找这本书</a>
      </div>
    </div>`;
  $("#book-fav").onclick = () => {
    toggleFav({ id, type: "书籍", title: `${b.title} — ${b.author}`, meta: data.date, link: "" });
    renderBook(data);
  };
}

function renderArchive(data) {
  fetch("/api/history").then(r => r.json()).then(({days}) => {
    const box = $("#archive-list");
    box.innerHTML = "";
    if (!days.includes(data.date)) days.unshift(data.date);
    days.forEach(d => {
      const el = document.createElement("div");
      el.className = "archive-item" + (d === data.date ? " today" : "");
      el.innerHTML = `<div class="d">${d}</div><div class="t">${d === data.date ? "今天 · 当前展示" : "点击回看"}</div>`;
      el.onclick = () => loadDaily(d);
      box.appendChild(el);
    });
  });
}

function renderFavs() {
  const box = $("#fav-list"), favs = getFavs();
  if (!favs.length) { box.innerHTML = `<div class="skeleton">还没有收藏。点击新闻或好书旁的 ★ 即可收藏。</div>`; return; }
  box.innerHTML = "";
  favs.forEach(f => {
    const el = document.createElement("div");
    el.className = "fav-item";
    el.innerHTML = `<div><div class="ft">${f.type === "书籍" ? "📚" : "📰"} ${f.title}</div>
      <div class="fm">${f.type} · ${f.meta}</div></div>
      ${f.link ? `<a class="fm" href="${f.link}" target="_blank" rel="noopener" style="color:var(--accent)">原文 →</a>` : ""}
      <button class="fav-remove">移除</button>`;
    el.querySelector(".fav-remove").onclick = () => saveFavs(getFavs().filter(x => x.id !== f.id));
    box.appendChild(el);
  });
}

/* ---------- 数据加载 ---------- */
async function loadDaily(day) {
  const r = await fetch(`/api/daily${day ? "?date=" + day : ""}`);
  const data = await r.json();
  $("#today-title").textContent = `${data.date} · 今日份的精神食粮`;
  $("#today-meta").textContent = `更新于 ${data.updated_at} · 新闻 ${data.news.length} 条 · 好书 1 本`;
  renderNews(data);
  renderBook(data);
  renderArchive(data);
  window.scrollTo({ top: 0, behavior: "smooth" });
}

renderFavs();
loadDaily();
setInterval(loadDaily, 30 * 60 * 1000); // 页面挂机时每30分钟自动同步

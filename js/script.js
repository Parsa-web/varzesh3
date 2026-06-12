const API_URL = "https://varzesh3-api.onrender.com/news";
const container = document.getElementById("news-container");
const errorEl = document.getElementById("error");
const loadingEl = document.getElementById("loading");

async function fetchNews() {
  try {
    const res = await fetch(API_URL);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    if (data.error) throw new Error(data.error);
    return data;
  } catch (err) {
    throw err;
  }
}

function renderCards(newsList) {
  container.innerHTML = "";
  newsList.forEach((item) => {
    const card = document.createElement("a");
    card.className = "news-card";
    card.href = item.url;
    card.target = "_blank";
    card.rel = "noopener noreferrer";

    const img = document.createElement("img");
    img.className = "news-card__img";
    img.alt = item.title || "News image";
    img.loading = "lazy";

    if (item.image) {
      img.src = item.image;
      img.onerror = () => { img.style.display = "none"; };
    } else {
      img.style.display = "none";
    }

    const title = document.createElement("h2");
    title.className = "news-card__title";
    title.textContent = item.title || "بدون عنوان";

    card.appendChild(img);
    card.appendChild(title);
    container.appendChild(card);
  });
}

async function main() {
  try {
    const news = await fetchNews();
    loadingEl.style.display = "none";
    if (news.length === 0) {
      errorEl.textContent = "هیچ خبری یافت نشد.";
      errorEl.style.display = "block";
      return;
    }
    renderCards(news);
  } catch (err) {
    loadingEl.style.display = "none";
    errorEl.textContent = `خطا در دریافت اخبار: ${err.message}`;
    errorEl.style.display = "block";
  }
}

main();

import { formatTracks } from "./export.mjs";

const copy = {
  en: {
    heading: "Yandex Music Playlist Exporter",
    label: "Public playlist link",
    load: "Preview tracks", txt: "Download TXT", csv: "Download CSV", languages: "Language",
    loading: "Loading playlist…", ready: (n) => `Tracks: ${n}`,
    invalid: "Enter a valid Yandex Music playlist link.",
    unavailable: "This playlist is missing or private.",
    limited: "Too many requests. Try again in a minute.",
    tooLarge: "This playlist exceeds the export size limit.",
    timeout: "Yandex Music took too long to respond.",
    incomplete: "Yandex Music returned an incomplete track list.",
    restricted: "Yandex Music restricts access for this export service (HTTP 451).",
    source: "Yandex Music could not provide this playlist. Try again later.",
  },
  ru: {
    heading: "Экспорт плейлистов Яндекс Музыки",
    label: "Ссылка на публичный плейлист",
    load: "Показать треки", txt: "Скачать TXT", csv: "Скачать CSV", languages: "Язык",
    loading: "Загружаем плейлист…", ready: (n) => `Треков: ${n}`,
    invalid: "Введите корректную ссылку на плейлист Яндекс Музыки.",
    unavailable: "Плейлист удалён или закрыт.",
    limited: "Слишком много запросов. Попробуйте через минуту.",
    tooLarge: "Плейлист превышает допустимый размер экспорта.",
    timeout: "Яндекс Музыка не успела ответить.",
    incomplete: "Яндекс Музыка вернула неполный список треков.",
    restricted: "Яндекс Музыка ограничивает доступ для этого сервиса экспорта (HTTP 451).",
    source: "Не удалось загрузить плейлист из Яндекс Музыки. Попробуйте позже.",
  },
};

const byId = (id) => document.getElementById(id);
const form = byId("form");
const input = byId("url");
const result = byId("result");
let language = "en";
let status = "";
let tracks = [];

function updateStatus() {
  byId("status").textContent = status === "ready"
    ? copy[language].ready(tracks.length)
    : copy[language][status] ?? "";
}

for (const locale of ["en", "ru"]) {
  byId(locale).addEventListener("click", () => {
    language = locale;
    document.documentElement.lang = locale;
    document.title = copy[locale].heading;
    byId("languages").setAttribute("aria-label", copy[locale].languages);

    for (const label of ["heading", "label", "load", "txt", "csv"]) {
      byId(label).textContent = copy[locale][label];
    }

    for (const option of ["en", "ru"]) {
      byId(option).setAttribute("aria-pressed", String(option === locale));
    }

    updateStatus();
  });
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (status === "loading") return;
  byId("load").disabled = true;
  result.hidden = true;
  byId("tracks").replaceChildren();
  tracks = [];
  status = "loading";
  updateStatus();

  try {
    const query = new URLSearchParams({ url: input.value.trim() });
    const response = await fetch("https://functions.yandexcloud.net/d4ell1nu62vkd3b981um?" + query, { credentials: "omit", signal: AbortSignal.timeout(12_000) });
    const payload = await response.json();

    if (response.ok) {
      tracks = payload.tracks;
      byId("title").textContent = payload.title;
      const items = tracks.map(({ artist, title }) => {
        const item = document.createElement("li");
        item.textContent = artist ? `${artist} — ${title}` : title;
        return item;
      });
      byId("tracks").replaceChildren(...items);
      result.hidden = false;
      status = "ready";
    } else {
      status = Object.hasOwn(copy[language], payload.error) ? payload.error : "source";
    }
  } catch (error) {
    status = error.name === "TimeoutError" ? "timeout" : "source";
  } finally {
    byId("load").disabled = false;
    updateStatus();
  }
});

for (const format of ["txt", "csv"]) {
  byId(format).addEventListener("click", () => {
    const type = format === "csv" ? "text/csv" : "text/plain";
    const file = new Blob([formatTracks(tracks, format)], { type: type + ";charset=utf-8" });
    const url = URL.createObjectURL(file);
    const link = document.createElement("a");
    link.href = url;
    link.download = "playlist." + format;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1_000);
  });
}

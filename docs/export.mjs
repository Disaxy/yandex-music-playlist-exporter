const oneLine = (value) => value.replace(/[\r\n\u2028\u2029]+/g, " ");

function csvCell(value) {
  const safe = /^[\s\u0000-\u001f]*[=+@\-＝＋＠－]|^[\t\r\n]/u.test(value)
    ? "'" + oneLine(value)
    : oneLine(value);
  return '"' + safe.replaceAll('"', '""') + '"';
}

export function formatTracks(tracks, format) {
  if (format === "csv") {
    const rows = tracks.map(({ artist, title }) => [artist, title].map(csvCell).join(","));
    return "\uFEFF" + ["Artist,Title", ...rows].join("\r\n") + "\r\n";
  }

  return tracks.map(({ artist, title }) => oneLine(artist ? `${artist} — ${title}` : title) + "\n").join("");
}

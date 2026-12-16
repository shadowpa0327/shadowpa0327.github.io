// Search and topic filters share a single visibility decision for each paper.
const query = document.querySelector("#paper-query");
const buttons = [...document.querySelectorAll(".topic-filter .topic-btn")];
const count = document.querySelector("#paper-count");
const clear = document.querySelector("#clear-filters");
const papers = [...document.querySelectorAll(".publications ol.bibliography > li")].map((item) => {
  const row = item.querySelector("[data-topics]");
  return {
    item,
    topics: row ? row.dataset.topics.split(/\s+/) : [],
    text: [...item.querySelectorAll(".title, .author, .periodical")]
      .map((field) => field.textContent)
      .join(" ")
      .toLowerCase(),
  };
});

function updatePapers() {
  const match = location.hash.match(/^#topic=([\w-]+)$/);
  const key = match && match[1];
  const topic = buttons.some((button) => button.dataset.topic === key) ? key : "all";
  const words = query.value.trim().toLowerCase().split(/\s+/);
  buttons.forEach((button) => {
    const active = button.dataset.topic === topic;
    button.classList.toggle("active", active);
    button.setAttribute("aria-pressed", String(active));
  });

  let total = 0;
  papers.forEach(({ item, topics, text }) => {
    const match = (topic === "all" || topics.includes(topic)) && words.every((word) => text.includes(word));
    item.classList.toggle("topic-hidden", !match);
    if (match) total++;
  });
  document.querySelectorAll(".publications h2.bibliography").forEach((heading) => {
    const list = heading.nextElementSibling;
    const empty = !list.querySelector(":scope > li:not(.topic-hidden)");
    heading.classList.toggle("topic-hidden", empty);
    list.classList.toggle("topic-hidden", empty);
  });
  count.textContent = total ? total + (total === 1 ? " publication" : " publications") : "No matching publications";
  clear.hidden = topic === "all" && !query.value;
}

function selectTopic(topic) {
  const url = new URL(location.href);
  url.hash = topic === "all" ? "" : "topic=" + topic;
  if (url.href !== location.href) history.pushState(null, "", url);
  updatePapers();
}

buttons.forEach((button) => button.addEventListener("click", () => selectTopic(button.dataset.topic)));
query.addEventListener("input", updatePapers);
clear.addEventListener("click", () => {
  query.value = "";
  selectTopic("all");
  query.focus();
});
document.querySelectorAll(".publications .topic-chip").forEach((chip) => {
  chip.addEventListener("click", (event) => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    selectTopic(chip.dataset.topic);
    query.focus({ preventScroll: true });
    query.scrollIntoView({ block: "start" });
  });
});
window.addEventListener("hashchange", updatePapers);
updatePapers();

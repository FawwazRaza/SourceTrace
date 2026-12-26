function findLinks() {
  const selection = window.getSelection()
  const root = selection && !selection.isCollapsed
    ? selection.getRangeAt(0).cloneContents()
    : document.querySelector("article, main") || document.body
  const urls = new Set()
  for (const link of root.querySelectorAll("a[href]")) {
    const href = link.getAttribute("href")
    if (!href || href.startsWith("#") || !URL.canParse(href, document.baseURI)) continue
    const url = new URL(href, document.baseURI)
    if (!["http:", "https:"].includes(url.protocol) || url.username || url.password) continue
    url.hash = ""
    if (url.href.length <= 2048) urls.add(url.href)
    if (urls.size === 200) break
  }
  return Array.from(urls)
}

const list = document.querySelector("#links")
const statusLine = document.querySelector("#status")
const button = document.querySelector("button")

function update() {
  const n = list.querySelectorAll(":checked").length
  statusLine.textContent = list.childElementCount ? n + " selected · choose 2–20 links" : "No links found. Try a wider selection."
  button.disabled = n < 2 || n > 20
}

async function loadLinks() {
  try {
    const [tab] = await chrome.tabs.query({active: true, currentWindow: true})
    const [page] = await chrome.scripting.executeScript({target: {tabId: tab.id}, func: findLinks})
    for (const url of page.result) {
      const row = document.createElement("label")
      const input = document.createElement("input")
      input.type = "checkbox"
      input.value = url
      row.append(input, url)
      list.append(row)
    }
    update()
  } catch {
    statusLine.textContent = "This page cannot be read. Try a regular web page."
  }
}

list.onchange = update
button.onclick = () => {
  const links = Array.from(list.querySelectorAll(":checked"), input => input.value)
  chrome.tabs.create({url: "http://127.0.0.1:5178/#links=" + encodeURIComponent(links.join("\n"))})
}
loadLinks()

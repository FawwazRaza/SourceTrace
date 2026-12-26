function findLinks() {
  const selection = window.getSelection()
  const range = selection && !selection.isCollapsed ? selection.getRangeAt(0) : null
  const root = range ? document.body : document.querySelector("main") || document.body
  const urls = new Set()

  function add(href) {
    if (!href || href.startsWith("#") || !URL.canParse(href, document.baseURI)) return
    const url = new URL(href, document.baseURI)
    if (!["http:", "https:"].includes(url.protocol) || url.username || url.password) return
    url.hash = ""
    for (const key of Array.from(url.searchParams.keys())) {
      if (/^(utm_|fbclid$|gclid$|msclkid$)/i.test(key)) url.searchParams.delete(key)
    }
    if (url.href.length <= 2048 && urls.size < 200) urls.add(url.href)
  }

  for (const link of root.querySelectorAll("a[href]")) {
    if (range && !range.intersectsNode(link)) continue
    if (!link.getClientRects().length || link.closest("script,style,nav,footer")) continue
    add(link.getAttribute("href"))
    if (urls.size === 200) break
  }
  const text = range ? selection.toString() : root.innerText
  const pattern = /https?:\/\/[^\s<>"']+|\b10\.\d{4,9}\/[-._;()/:a-z0-9]+/gi
  for (const match of text.matchAll(pattern)) {
    let url = match[0].replace(/[.,;!?\]}]+$/, "")
    while (url.endsWith(")") && url.split(")").length > url.split("(").length) url = url.slice(0,-1)
    add(url.startsWith("10.") ? "https://doi.org/" + url : url)
  }
  return Array.from(urls)
}

const list = document.querySelector("#links")
const statusLine = document.querySelector("#status")
const button = document.querySelector("#open")
const toggle = document.querySelector("#toggle")
toggle.onclick = () => {
  const clear = list.querySelector(":checked")
  list.querySelectorAll("input").forEach((box, i) => { box.checked = !clear && i < 20 })
  update()
}

function update() {
  const n = list.querySelectorAll(":checked").length
  statusLine.textContent = list.childElementCount ? n + " selected · choose 2–20 links" : "No links found. Try a wider selection."
  toggle.hidden = !list.childElementCount
  toggle.textContent = n ? "Clear" : (list.childElementCount > 20 ? "Select first 20" : "Select all")
  button.disabled = n < 2 || n > 20
}

async function loadLinks() {
  try {
    const [tab] = await chrome.tabs.query({active: true, currentWindow: true})
    document.querySelector("#map").onclick = () => {
      chrome.tabs.create({url: chrome.runtime.getURL("map.html?tab=" + tab.id)})
    }
    const [page] = await chrome.scripting.executeScript({target: {tabId: tab.id}, func: findLinks})
    if (!page.result) throw Error()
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

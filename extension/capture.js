function captureReport() {
  const selection = window.getSelection()
  const selected = selection && !selection.isCollapsed ? selection.getRangeAt(0) : null
  const answers = document.querySelectorAll('[data-message-author-role="assistant"],model-response,[data-testid="assistant-message"]')
  const root = selected ? document.body : answers[answers.length - 1] ||
    document.querySelector("article:only-of-type") || document.querySelector("main") || document.body
  const lines = []
  let line = ""
  function flush() {
    if (line.trim()) lines.push(line.trim())
    line = ""
  }
  function visit(node) {
    if (selected && !selected.intersectsNode(node)) return
    if (node.nodeType === Node.TEXT_NODE) {
      const start = selected?.startContainer === node ? selected.startOffset : 0
      const end = selected?.endContainer === node ? selected.endOffset : node.length
      line += node.data.slice(start, end).replace(/\s+/g," ")
      return
    }
    if (node.nodeType !== Node.ELEMENT_NODE ||
        node.matches("script,style,svg,nav,footer,textarea,input,select,[hidden],[aria-hidden=true]")) return
    const style = getComputedStyle(node)
    if (style.display === "none" || style.visibility === "hidden") return
    if (node.matches("a[href]") && !node.getAttribute("href").startsWith("#") &&
        ["https:", "http:"].includes(node.protocol) && !node.username && !node.password) {
      const name = node.innerText.replace(/[\[\]\n]/g, " ").trim() || node.hostname
      line += " [" + name + "](" + node.href + ") "
      return
    }
    const block = node.matches("p,h1,h2,h3,h4,h5,h6,div,li,tr,br,section,blockquote")
    if (block) flush()
    if (node.matches("h1,h2,h3,h4,h5,h6")) line = "# "
    if (node.matches("li") && node.parentElement.tagName === "OL") {
      line = (Array.from(node.parentElement.children).indexOf(node) + node.parentElement.start) + ". "
    }
    for (const child of node.childNodes) visit(child)
    if (block) flush()
  }
  visit(root)
  flush()
  return lines.join("\n")
}

async function importTab() {
  const tab = new URLSearchParams(location.search).get("tab")
  if (!tab) return
  history.replaceState(null, "", location.pathname)
  try {
    const [page] = await chrome.scripting.executeScript({target: {tabId: Number(tab)}, func: captureReport})
    if (!page.result) throw Error()
    byId("text").value = page.result
    load(page.result)
  } catch {
    byId("message").textContent = "The selected tab could not be read. Paste the report with its references here."
  }
}

importTab()

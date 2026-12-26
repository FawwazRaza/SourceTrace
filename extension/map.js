const byId = id => document.getElementById(id)
let graph
let page = 0
let focusClaim = 0
const limit = 8

function element(tag, text, parent) {
  const node = document.createElement(tag)
  node.textContent = text
  parent.append(node)
  return node
}

function sourceLink(holder, id, full) {
  const source = graph.sources[id - 1]
  const link = element("a", full ? source.url : new URL(source.url).hostname, holder)
  link.href = source.url
  link.target = "_blank"
  link.rel = "noreferrer"
  link.title = source.url
}

function show(data) {
  const {sources, claims, unresolved} = data
  if (!Array.isArray(sources) || !sources.length) throw Error("No web citations found. Include the reference list or expand hidden links first.")
  if (!Array.isArray(claims) || !Array.isArray(unresolved) || sources.length > 500 || claims.length > 2000)
    throw Error("Use a SourceTrace graph with up to 500 sources and 2,000 cited passages.")
  for (const source of sources) {
    if (typeof source.url !== "string" || !address(source.url)) throw Error("Invalid source URL.")
    source.url = address(source.url)
    source.count = 0
  }
  let total = 0
  for (const claim of claims) {
    if (typeof claim.text !== "string" || typeof claim.section !== "string" || !Array.isArray(claim.sources))
      throw Error("Invalid cited passage.")
    claim.sources = Array.from(new Set(claim.sources))
    for (const id of claim.sources) {
      if (!Number.isInteger(id) || !sources[id - 1]) throw Error("Missing source.")
      sources[id - 1].count++
      total++
    }
  }
  graph = data
  byId("message").textContent = ""
  byId("entry").open = false
  byId("result").hidden = false
  byId("stats").textContent = claims.length + " cited passages · " + sources.length + " sources · " + total + " connections"
  const unused = sources.filter(s => !s.count).length
  byId("warning").textContent = (data.warning ? data.warning + " " : "") + (unused ? unused + " listed without a linked passage. " : "") +
    (unresolved.length ? "Unresolved references: " + unresolved.join(", ") : "")
  const filter = byId("filter")
  filter.replaceChildren(new Option("All sources", ""))
  byId("links").replaceChildren()
  byId("library").textContent = "All source URLs (" + sources.length + ")"
  sources.forEach((source, i) => {
    filter.add(new Option((i+1) + " · " + new URL(source.url).hostname + " (" + source.count + ")", i+1))
    const li = element("li", "", byId("links"))
    sourceLink(li, i+1, true)
    li.append(" · " + source.count + " linked")
  })
  byId("search").value = ""
  reset()
}

function drawLines() {
  const board = byId("board").getBoundingClientRect()
  const svg = document.querySelector("#board svg")
  svg.replaceChildren()
  for (const card of byId("claims").children) {
    const a = card.getBoundingClientRect()
    const claim = graph.claims[card.dataset.id - 1]
    for (const id of claim.sources) {
      const b = byId("source-" + id).getBoundingClientRect()
      const x = a.right - board.left
      const y = a.top + a.height / 2 - board.top
      const u = b.left - board.left
      const v = b.top + b.height / 2 - board.top
      const mid = (x + u) / 2
      const path = document.createElementNS(svg.namespaceURI, "path")
      path.setAttribute("d", "M"+x+" "+y+" C"+mid+" "+y+" "+mid+" "+v+" "+u+" "+v)
      path.setAttribute("fill","none")
      path.setAttribute("stroke", !focusClaim || focusClaim === Number(card.dataset.id) ? "#0b8973" : "#dce6dd")
      path.setAttribute("stroke-width","2")
      svg.append(path)
    }
  }
}

function render() {
  const query = byId("search").value.trim().toLowerCase()
  const id = Number(byId("filter").value)
  const matches = graph.claims.map((claim, i) => ({...claim, number: i+1})).filter(c =>
    (!id || c.sources.includes(id)) && (c.section + " " + c.text).toLowerCase().includes(query))
  const start = page * limit
  const items = matches.slice(start, start + limit)
  byId("position").textContent = items.length ? (start+1) + "–" + (start + items.length) + " of " + matches.length : "No linked passages"
  byId("next").disabled = start + limit >= matches.length
  byId("prev").disabled = page === 0
  byId("claims").replaceChildren()
  byId("sources").replaceChildren()
  const ids = new Set()
  for (const claim of items) {
    const card = element("button", "", byId("claims"))
    card.className = "card"
    card.dataset.id = claim.number
    element("small", claim.number + " · " + claim.section, card)
    element("span", claim.text, card).dir = "auto"
    card.setAttribute("aria-label", claim.text + " · sources " + claim.sources.join(", "))
    card.onclick = () => {
      focusClaim = focusClaim === claim.number ? 0 : claim.number
      for (const child of byId("claims").children) {
        child.classList.toggle("active", Number(child.dataset.id) === focusClaim)
        child.setAttribute("aria-pressed", child.classList.contains("active"))
      }
      drawLines()
    }
    claim.sources.forEach(n => ids.add(n))
  }
  if (id) ids.add(id)
  if (!graph.claims.length && !id) graph.sources.forEach((s,i) => ids.add(i+1))
  for (const n of Array.from(ids).sort((a,b) => a-b)) {
    const source = graph.sources[n-1]
    const card = element("div", "", byId("sources"))
    card.className = n === id ? "card active" : "card"
    card.id = "source-" + n
    element("small", "Source " + n + " · " + source.count + " linked", card)
    sourceLink(card, n, false)
    element("div", source.paper || new URL(source.url).pathname.slice(0,65), card)
  }
  drawLines()
}

function reset() {
  page = 0
  focusClaim = 0
  render()
}

function load(text) {
  try {
    show(parseReport(text))
  } catch (error) {
    byId("message").textContent = error.message
    byId("result").hidden = true
  }
}

function save(name, text, type) {
  const link = document.createElement("a")
  link.href = URL.createObjectURL(new Blob([text], {type}))
  link.download = name
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
}

byId("json").onclick = () => save("citation-map.json", JSON.stringify(graph, null, 2), "application/json")
byId("markdown").onclick = () => {
  const lines = ["flowchart LR"]
  graph.sources.forEach((s,i) => lines.push('  S'+(i+1)+'["'+(i+1)+' · '+new URL(s.url).hostname.replace(/[^a-z0-9.-]/gi,"")+'"]'))
  graph.claims.forEach((c,i) => {
    lines.push('  C'+(i+1)+'["Claim '+(i+1)+'"]')
    for (const n of c.sources) lines.push("  C"+(i+1)+" --> S"+n)
  })
  save("citation-map.mmd", lines.join("\n"), "text/plain")
}
byId("prev").onclick = () => { page--; focusClaim = 0; render() }
byId("next").onclick = () => { page++; focusClaim = 0; render() }
byId("clear").onclick = () => { byId("search").value = ""; byId("filter").value = ""; reset() }
byId("filter").onchange = byId("search").oninput = reset
byId("text").oninput = () => { byId("result").hidden = true }
byId("build").onclick = () => load(byId("text").value)
byId("file").onchange = async event => {
  const file = event.target.files[0]
  if (!file) return
  event.target.value = ""
  try {
    if (file.size > 4000000) throw Error("File exceeds 4 MB.")
    const text = await file.text()
    if (file.name.toLowerCase().endsWith(".json")) {
      byId("text").value = ""
      show(JSON.parse(text))
    } else {
      byId("text").value = text
      load(text)
    }
  } catch (error) {
    byId("result").hidden = true
    byId("message").textContent = error.message
  }
}
new ResizeObserver(() => { if (graph) drawLines() }).observe(byId("board"))
const initial = JSON.parse(byId("data").textContent)
if (initial) show(initial)

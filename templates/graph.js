const graph = document.querySelector("#graph")
const sources = Array.from(document.querySelectorAll(".number"))
const pairs = Array.from(document.querySelectorAll("article"))
const reset = document.querySelector("#reset")

function shape(tag, attrs) {
  const element = document.createElementNS(graph.namespaceURI, tag)
  for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, value)
  graph.append(element)
  return element
}

const groups = new Map()
for (const source of document.querySelectorAll(".source")) {
  for (const id of JSON.parse(source.dataset.ids)) {
    if (!groups.has(id)) groups.set(id, [])
    groups.get(id).push(source)
  }
}
const list = document.querySelector("#groups")
list.replaceChildren()
if (!groups.size) list.textContent = "No paper identifiers found."
for (const [id, members] of groups) {
  const group = document.createElement("div")
  group.textContent = id
  for (const source of members) {
    const link = document.createElement("a")
    link.href = "#" + source.id
    link.textContent = source.querySelector(".number").textContent + " · " + source.querySelector("a").getAttribute("href")
    group.append(link)
  }
  list.append(group)
}

function arrow(from, to, color) {
  const angle = Math.atan2(to.y - from.y, to.x - from.x)
  const x = to.x - 17 * Math.cos(angle)
  const y = to.y - 17 * Math.sin(angle)
  shape("path", {d: "M0 0 L-9 4 L-9 -4 Z", fill: color,
    transform: "translate(" + x + " " + y + ") rotate(" + (angle * 180 / Math.PI) + ")"})
}

const points = sources.map((source, index) => {
  const angle = 2 * Math.PI * index / sources.length - Math.PI / 2
  return {x: 121 * Math.cos(angle), y: 121 * Math.sin(angle)}
})

function draw(id) {
  graph.replaceChildren()
  shape("circle", {cx: 0, cy: 0, r: 121, fill: "none", stroke: "#cddbd5", "stroke-dasharray": "3 4"})
  for (const pair of pairs) {
    const {a, b} = pair.dataset
    pair.hidden = id ? a !== id && b !== id : Boolean(selected.length && !selected.includes(a) && !selected.includes(b))
    const from = points[a - 1]
    const to = points[b - 1]
    const color = pair.hidden ? "#ccd6d1" : "#128575"
    if (pair.dataset.forward === "True") arrow(from, to, color)
    if (pair.dataset.reverse === "True") arrow(to, from, color)
    shape("line", {x1: from.x, y1: from.y, x2: to.x, y2: to.y,
      stroke: color, "stroke-width": 2})
  }
  sources.forEach((source, i) => {
    const number = source.dataset.id
    const {x, y} = points[i]
    const active = id ? number === id : selected.includes(number)
    source.setAttribute("aria-pressed", active)
    source.onclick = () => draw(id === number ? "" : number)
    const circle = shape("circle", {cx: x, cy: y, r: 15, fill: active ? "#183732" : "#087666"})
    const label = shape("text", {x, y: y + 5, "text-anchor": "middle", fill: "white"})
    label.textContent = number
    circle.setAttribute("tabindex", "0")
    circle.setAttribute("role", "button")
    circle.setAttribute("aria-label", "Filter source " + number)
    circle.onclick = label.onclick = source.onclick
    circle.onkeydown = event => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault()
        source.click()
        graph.querySelectorAll("[role=button]")[i].focus()
      }
    }
  })
  reset.hidden = !id && !selected.length
  document.querySelector("#empty").hidden = pairs.some(pair => !pair.hidden)
}

reset.onclick = () => {
  selected = []
  if (claim) {
    claim.value = ""
    claim.onchange()
  } else draw("")
}
draw("")

function download(name, content, type) {
  const link = document.createElement("a")
  link.href = URL.createObjectURL(new Blob([content], {type}))
  link.download = name
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
}

document.querySelector("#json").onclick = () => {
  download("sourcetrace-report.json", document.querySelector("#result").textContent, "application/json")
}

const save = document.querySelector("#save")
if (location.protocol === "file:") {
  save.hidden = true
  document.querySelector(".new")?.remove()
  document.querySelector(".brand").removeAttribute("href")
}
save.onclick = () => {
  const copy = document.documentElement.cloneNode(true)
  if (claim) {
    copy.querySelector("#decisions").replaceChildren()
    copy.querySelector("#statement").textContent = ""
    copy.querySelector("#feedback").textContent = "Load your saved notes to restore citation assessments."
  }
  for (const link of copy.querySelectorAll("[data-file]")) link.removeAttribute("href")
  download("sourcetrace-report.html", "<!doctype html>" + copy.outerHTML, "text/html")
}

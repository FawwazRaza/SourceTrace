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
    shape("line", {x1: from.x, y1: from.y, x2: to.x, y2: to.y,
      stroke: pair.hidden ? "#ccd6d1" : "#128575", "stroke-width": 2})
  }
  sources.forEach((source, i) => {
    const number = source.dataset.id
    const {x, y} = points[i]
    const active = id ? number === id : selected.includes(number)
    source.setAttribute("aria-pressed", active)
    source.onclick = () => draw(active ? "" : number)
    const circle = shape("circle", {cx: x, cy: y, r: 15, fill: active ? "#183732" : "#087666"})
    const label = shape("text", {x, y: y + 5, "text-anchor": "middle", fill: "white"})
    label.textContent = number
    circle.onclick = label.onclick = source.onclick
  })
  reset.hidden = !id
  document.querySelector("#empty").hidden = pairs.some(pair => !pair.hidden)
}

reset.onclick = () => draw("")
draw("")

function download(name, content, type) {
  const link = document.createElement("a")
  link.href = URL.createObjectURL(new Blob([content], {type}))
  link.download = name
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
}

const save = document.querySelector("#save")
if (location.protocol === "file:") {
  save.hidden = true
  document.querySelector(".new").hidden = true
  document.querySelector(".brand").removeAttribute("href")
}
save.onclick = () => {
  download("sourcetrace-report.html", "<!doctype html>" + document.documentElement.outerHTML, "text/html")
}

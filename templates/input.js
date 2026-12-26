const entry = document.querySelector("#entry")
const text = document.querySelector("#text")
const selection = document.querySelector("#selection")
const choices = document.querySelector("#choices")
const message = document.querySelector("#message")
const submit = document.querySelector("#submit")
const pdf = document.querySelector("#pdf")
pdf.onchange = () => {
  document.querySelector("#pdfnames").textContent = Array.from(pdf.files, file => file.name).join(", ") || "No PDFs selected"
}
let limit = 20
if (location.hash.startsWith("#links=")) {
  const links = new URLSearchParams(location.hash.slice(1)).get("links")
  history.replaceState(null, "", location.pathname)
  text.value = links.slice(0, 50000)
}

function warn(value) {
  message.hidden = !value
  message.textContent = value
}

document.querySelector("#file").onchange = async event => {
  const file = event.target.files[0]
  if (!file) return
  event.target.value = ""
  if (file.size > 10000000) return warn("Choose a report up to 10 MB.")
  const data = new FormData()
  data.set("report", file)
  const filename = document.querySelector("#filename")
  filename.textContent = "Reading report…"
  entry.inert = true
  try {
    const response = await fetch("/import", {method: "POST", body: data})
    const result = await response.json()
    if (!response.ok) throw Error(result.error)
    text.value = result.text
    filename.textContent = file.name + " · " + text.value.length + " characters"
    warn(result.warning)
  } catch (error) {
    filename.textContent = "Import failed. Previous text retained."
    warn(error.message)
  } finally {
    entry.inert = false
  }
}

document.querySelector("#map").onclick = async () => {
  warn("")
  try {
    const response = await fetch("/map", {method: "POST", body: new FormData(entry)})
    if (!response.ok) return warn((await response.json()).error)
    const url = URL.createObjectURL(new Blob([await response.text()], {type: "text/html;charset=utf-8"}))
    const link = document.createElement("a")
    link.href = url
    link.target = "_blank"
    link.rel = "noopener"
    link.click()
    setTimeout(() => URL.revokeObjectURL(url), 60000)
  } catch {
    warn("Could not build the map. Check the local server.")
  }
}

document.querySelector("#example").onclick = () => {
  document.querySelector("#filename").textContent = "transformer.md"
  text.value = JSON.parse(document.querySelector("#example-text").textContent)
  warn("")
}

document.querySelector("#back").onclick = () => {
  selection.hidden = true
  entry.hidden = false
  warn("")
}

function update() {
  const n = choices.querySelectorAll(":checked").length + pdf.files.length
  document.querySelector("#total").textContent = n + " selected · choose 2–" + limit
  submit.disabled = n < 2 || n > limit
}

choices.onchange = update
entry.onsubmit = async event => {
  event.preventDefault()
  warn("")
  try {
    const files = Array.from(pdf.files)
    if (files.length > 3 || files.some(file => file.size > 10000000)) return warn("Choose up to three PDFs under 10 MB each.")
    const input = new FormData(entry)
    if (files.length) input.set("local", "yes")
    const response = await fetch("/review", {method: "POST", body: input})
    const data = await response.json()
    if (!response.ok) return warn(data.error)
    if (data.links.length + files.length < 2) return warn("Add another distinct link to compare sources.")
    document.querySelector("#original").value = text.value
    limit = data.limit
    choices.replaceChildren()
    for (const link of data.links) {
      const label = document.createElement("label")
      const input = document.createElement("input")
      input.type = "checkbox"
      input.name = "url"
      input.value = link.url
      input.checked = choices.childElementCount + files.length < limit
      const address = document.createElement("span")
      address.textContent = link.url + (link.count > 1 ? "  × " + link.count : "")
      label.append(input, address)
      choices.append(label)
    }
    document.querySelector("#count").textContent = data.links.length + " distinct links"
    document.querySelector("#local").textContent = files.map(file => file.name).join(" · ")
    entry.hidden = true
    selection.hidden = false
    update()
  } catch {
    warn("Could not read the report. Check the file size and local server.")
  }
}

selection.onsubmit = async event => {
  if (pdf.files.length) event.preventDefault()
  submit.textContent = "Comparing sources…"
  submit.disabled = true
  if (!pdf.files.length) return
  const files = Array.from(pdf.files)
  try {
    const response = await fetch("/report", {method: "POST", body: new FormData(selection)})
    if (!response.ok) throw Error()
    const html = await response.text()
    document.open()
    document.write(html)
    document.close()
    for (const link of document.querySelectorAll("[data-file]")) {
      const file = files[Number(link.dataset.file)]
      link.href = URL.createObjectURL(file) + "#page=" + link.dataset.page
    }
  } catch {
    warn("Unable to compare these files. Check the file size and format.")
    submit.textContent = "Trace sources →"
    update()
  }
}

window.onpageshow = () => {
  submit.textContent = "Trace sources →"
  update()
}

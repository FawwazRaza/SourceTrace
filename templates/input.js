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
  if (file.size > 800000) return warn("File too large.")
  text.value = await file.text()
  warn("")
}

document.querySelector("#example").onclick = () => {
  text.value = [
    "https://arxiv.org/abs/1706.03762",
    "https://research.google/pubs/attention-is-all-you-need/",
    "https://huggingface.co/papers/1706.03762",
    "https://aclanthology.org/2023.acl-long.334/"
  ].join("\n")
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

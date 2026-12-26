const claim = document.querySelector("#claim")
let selected = []
if (claim) {
  const claims = JSON.parse(document.querySelector("#claims").textContent)
  const urls = Array.from(document.querySelectorAll(".source a"), link => link.getAttribute("href") || link.textContent)
  const labels = ["Unclear", "Original publication", "Republication", "Commentary"]
  const feedback = document.querySelector("#feedback")
  const decisions = document.querySelector("#decisions")
  let notes = {}
  let support = {}
  const verdicts = ["Unchecked", "Supports", "Partial support", "Contradicts", "No support"]
  const total = claims.reduce((n, item) => n + item.sources.length, 0)

  function progress() {
    const reviewed = Object.values(support).filter(value => value !== "Unchecked").length
    document.querySelector("#progress").textContent = reviewed + " of " + total + " citations assessed. "
  }

  function showClaim() {
    const item = claims[claim.value]
    selected = item ? item.sources.map(String) : []
    document.querySelector("#statement").textContent = item ? item.text : ""
    decisions.replaceChildren()
    for (const id of selected) {
      const row = document.createElement("label")
      row.className = "row"
      row.append(id + " · " + document.querySelector("#source-" + id + " a").textContent)
      const choice = document.createElement("select")
      const key = claim.value + "-" + id
      for (const label of labels) choice.add(new Option(label, label))
      choice.value = notes[key] || labels[0]
      choice.onchange = () => {
        notes[key] = choice.value
        feedback.textContent = "Unsaved changes. Save notes to keep these labels."
      }
      choice.setAttribute("aria-label", "Role of source " + id)
      const verdict = document.createElement("select")
      verdict.setAttribute("aria-label", "Evidence from source " + id)
      for (const label of verdicts) verdict.add(new Option(label, label))
      verdict.value = support[key] || verdicts[0]
      verdict.onchange = () => {
        support[key] = verdict.value
        progress()
        feedback.textContent = "Save notes to keep this assessment."
      }
      row.append(choice, verdict)
      decisions.append(row)
    }
    progress()
    draw("")
  }

  claim.onchange = showClaim
  document.querySelector("#notes").onclick = () => {
    download("sourcetrace-notes.json", JSON.stringify({urls, claims, notes, support}, null, 2), "application/json")
    feedback.textContent = "Notes exported with the cited sentences."
  }
  document.querySelector("#load").onchange = async event => {
    try {
      const data = JSON.parse(await event.target.files[0].text())
      if (JSON.stringify(data.urls) !== JSON.stringify(urls) ||
          JSON.stringify(data.claims) !== JSON.stringify(claims) ||
          !data.notes || typeof data.notes !== "object" || Array.isArray(data.notes) ||
          !Object.values(data.notes).every(label => labels.includes(label))) throw Error()
      const loaded = data.support ?? {}
      if (typeof loaded !== "object" || Array.isArray(loaded)) throw Error()
      for (const [key, value] of Object.entries(loaded)) {
        const [index, id] = key.split("-")
        if (key !== Number(index) + "-" + Number(id) ||
            !claims[index]?.sources.includes(Number(id)) || !verdicts.includes(value)) throw Error()
      }
      support = loaded
      notes = data.notes
      showClaim()
      feedback.textContent = "Notes loaded."
    } catch {
      feedback.textContent = "Choose notes saved for this exact report and source selection."
    }
    event.target.value = ""
  }
  progress()
  claim.value = ""
  decisions.replaceChildren()
  document.querySelector("#statement").textContent = ""
}

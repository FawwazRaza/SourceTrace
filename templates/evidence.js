const result = JSON.parse(document.querySelector("#result").textContent)
const families = result.pages.map(page => [page.number])
for (const pair of result.pairs) {
  if (!["Same reference", "Shared text"].includes(pair.kind)) continue
  const first = families.find(group => group.includes(pair.a))
  const second = families.find(group => group.includes(pair.b))
  if (first === second) continue
  first.push(...second)
  families.splice(families.indexOf(second), 1)
}

const clusters = document.querySelector("#clusters")
clusters.replaceChildren()
for (const members of families) {
  if (members.length < 2) continue
  const chip = document.createElement("button")
  chip.className = "family"
  chip.textContent = "Sources " + members.sort((a, b) => a - b).join(" + ")
  chip.onclick = () => {
    if (claim) {
      claim.value = ""
      claim.onchange()
    }
    selected = members.map(String)
    draw("")
    document.querySelector(".overview").scrollIntoView({behavior: "smooth", block: "center"})
  }
  clusters.append(chip)
}
if (!clusters.children.length) document.querySelector("#families").hidden = true

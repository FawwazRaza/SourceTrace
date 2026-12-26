function sequences(text) {
  const words = (text.toLowerCase().match(/[\p{L}\p{N}_]+/gu) || []).slice(0, 12000)
  const phrases = new Set()
  for (let i = 0; i + 8 <= words.length; i++) phrases.add(words.slice(i, i + 8).join(" "))
  return phrases
}

const form = document.querySelector("#compare")
const output = document.querySelector("#output")
form.oninput = () => { output.hidden = true }
form.onsubmit = event => {
  event.preventDefault()
  const [a, b] = Array.from(form.querySelectorAll("textarea"), field => sequences(field.value))
  const shared = Array.from(a).filter(phrase => b.has(phrase))
  const size = Math.min(a.size, b.size)
  const match = shared.length >= 18 && shared.length / size >= .15
  const short = size < 18
  document.querySelector("#outcome").textContent = short ? "More text needed" :
    match ? "Shared text found" : "Below the match threshold"
  document.querySelector("#score").textContent = short ?
    "Each passage needs at least 18 distinct eight-word sequences. Try longer excerpts." :
    shared.length + " of " + size + " distinct eight-word sequences from the shorter set match (" +
    Math.round(100 * shared.length / size) + "%). The threshold is 18 shared sequences and 15% overlap."
  const excerpt = document.querySelector("#passage")
  excerpt.hidden = !shared.length || short
  excerpt.textContent = shared[0] || ""
  output.hidden = false
  output.scrollIntoView({behavior: "smooth", block: "nearest"})
}

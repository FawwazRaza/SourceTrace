function address(raw) {
  try {
    const url = new URL(raw)
    if (!["http:", "https:"].includes(url.protocol) || url.username || url.password || url.port) return ""
    url.hash = ""
    for (const key of Array.from(url.searchParams.keys())) {
      if (/^(utm_|fbclid$|gclid$|msclkid$)/i.test(key)) url.searchParams.delete(key)
    }
    return url.href.length <= 2048 ? url.href : ""
  } catch {
    return ""
  }
}

function parseReport(text) {
  if (text.length > 200000) throw Error("Use up to 200,000 characters.")
  const references = new Map()
  const listed = new Set()
  const unresolved = new Set()
  const body = []
  const claims = []
  const sources = []
  const numbers = new Map()
  const pattern = /https?:\/\/[^\s<>"']+|\b10\.\d{4,9}\/[-._;()/:a-z0-9]+/gi
  function clean(value) {
    let raw = value.replace(/[.,;!?\]}]+$/, "")
    while (raw.endsWith(")") && raw.split(")").length > raw.split("(").length) raw = raw.slice(0,-1)
    return address(raw.startsWith("10.") ? "https://doi.org/" + raw : raw)
  }
  function number(url) {
    if (!numbers.has(url)) {
      sources.push({url, count: 0})
      numbers.set(url, sources.length)
    }
    return numbers.get(url)
  }
  let section = "Report"
  let bibliography = false
  for (const raw of text.split(/\r?\n/)) {
    let line = raw.trim()
    const heading = line.replace(/^[#* ]+|[:* ]+$/g,"")
    if (/^(sources|references|works cited|citations|bibliography)$/i.test(heading)) {
      bibliography = true
      continue
    }
    if (line.startsWith("#")) {
      section = heading
      bibliography = false
      continue
    }
    if (bibliography) {
      line = line.replace(/(?:\barxiv\s*:\s*|(?<![/\w])abs\/)(\d{4}\.\d{4,5}(?:v\d+)?)/gi, "https://arxiv.org/abs/$1")
    }
    const ref = line.match(/^(?:\[(\^?\d+)\]:?|【(\d+)】|(\d+)[.)])\s*(.+)$/)
    const urls = (line.match(pattern) || []).map(clean).filter(Boolean)
    if (urls.length && (bibliography || (ref && !ref[3] && !ref[4].startsWith("(")))) {
      for (const url of urls) listed.add(url)
      if (ref) {
        const key = ref[1] || ref[2] || ref[3]
        if (!references.has(key)) references.set(key, new Set())
        for (const url of urls) references.get(key).add(url)
      }
    } else if (line) body.push({line, section})
  }
  for (const {line, section} of body) {
    const targets = []
    function tag(url, label) {
      if (!url) return label
      targets.push({url, label})
      return "\x01" + (targets.length - 1) + "\x02"
    }
    const marked = line.replace(/([.!?]) +((?:\[\^?\d+(?:, *\d+)*\] *)+)$/, " $2$1").replace(/[\x01\x02]/g,"")
      .replace(/\[([^\]]*)\]\(<?(https?:\/\/[^\s<>]+?)>?\)/gi, (_, name, url) => tag(address(url), name))
      .replace(pattern, value => tag(clean(value),value))
      .replace(/\[(\^?\d+(?:\s*,\s*\d+)*)\]|【(\d+)】/g, (label, a, b) =>
        (a || b).split(",").map(part => {
          const key = part.trim()
          const refs = references.get(key)
          if (refs?.size === 1) return tag(refs.values().next().value, "[" + key + "]")
          unresolved.add(key)
          return "[" + key + "]"
        }).join(" "))
    for (const sentence of marked.split(/(?<=[.!?؟۔])\s+/)) {
      const ids = new Set()
      const value = sentence.replace(/\x01(\d+)\x02/g, (_, index) => {
        const target = targets[index]
        ids.add(number(target.url))
        return target.label
      })
      if (!ids.size) continue
      for (const id of ids) sources[id - 1].count++
      claims.push({text: value, section, sources: Array.from(ids)})
    }
  }
  for (const url of listed) number(url)
  return {claims, sources, unresolved: Array.from(unresolved)}
}

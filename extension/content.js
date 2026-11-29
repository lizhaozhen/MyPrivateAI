(() => {
  if (window.__myPrivateAIListener) return
  window.__myPrivateAIListener = true
  const fields = new Map()

  chrome.runtime.onMessage.addListener((message, _sender, respond) => {
    if (message.type === 'SCAN_FIELDS') respond({ fields: scanFields() })
    if (message.type === 'APPLY_FIELDS') respond({ filled: applyFields(message.values || {}) })
  })

  function scanFields() {
    fields.clear()
    const candidates = document.querySelectorAll('input, textarea, select')
    candidates.forEach((element, index) => addField(element, index))
    return [...fields.values()].map(({ element, ...field }) => field)
  }

  function addField(element, index) {
    if (!isEligible(element)) return
    const label = getLabel(element)
    if (!label) return
    const id = `field-${index}`
    const options = element instanceof HTMLSelectElement
      ? [...element.options].filter((option) => option.value).map((option) => option.text.trim()).slice(0, 60)
      : []
    fields.set(id, { id, label, field_type: element.type || element.tagName.toLowerCase(),
      placeholder: element.placeholder || '', autocomplete: element.autocomplete || '',
      required: element.required, options, element })
  }

  function isEligible(element) {
    if (element.disabled || element.readOnly || element.value.trim()) return false
    if (element instanceof HTMLInputElement) {
      return !['hidden', 'password', 'file', 'submit', 'button', 'reset', 'checkbox', 'radio'].includes(element.type)
    }
    return element instanceof HTMLTextAreaElement || element instanceof HTMLSelectElement
  }

  function getLabel(element) {
    const label = element.labels?.[0]?.innerText || element.getAttribute('aria-label')
    return (label || element.placeholder || element.name || element.id || '').trim().slice(0, 240)
  }

  function applyFields(values) {
    let filled = 0
    Object.entries(values).forEach(([id, value]) => {
      const entry = fields.get(id)
      if (!entry || !entry.element.isConnected || entry.element.value.trim()) return
      if (setValue(entry.element, value)) filled += 1
    })
    return filled
  }

  function setValue(element, value) {
    if (element instanceof HTMLSelectElement) {
      const option = [...element.options].find((item) => item.text.trim() === value || item.value === value)
      if (!option) return false
      element.value = option.value
    } else {
      element.value = value
    }
    element.dispatchEvent(new Event('input', { bubbles: true }))
    element.dispatchEvent(new Event('change', { bubbles: true }))
    return true
  }
})()

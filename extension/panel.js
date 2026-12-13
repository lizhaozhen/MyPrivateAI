const scanButton = document.querySelector('#scan')
const applyButton = document.querySelector('#apply')
const statusText = document.querySelector('#status')
const results = document.querySelector('#results')
let suggestions = []
let scannedFields = []
let activeTab = null

scanButton.addEventListener('click', scanAndSuggest)
applyButton.addEventListener('click', applySelected)
initialize()

async function initialize() {
  scanButton.disabled = true
  try {
    activeTab = await chrome.runtime.sendMessage({ type: 'GET_ACTIVE_TAB' })
    if (activeTab.error || !activeTab.url) throw new Error(activeTab.error || 'Cannot access this page.')
    scanButton.disabled = false
  } catch (error) {
    statusText.textContent = error.message || 'Open the extension from a regular web page.'
  }
}

async function scanAndSuggest() {
  setBusy(true, 'Reading blank fields…')
  results.replaceChildren()
  applyButton.hidden = true
  try {
    const granted = await chrome.permissions.request({ origins: [sitePattern(activeTab.url)] })
    if (!granted) throw new Error('Allow this site in Chrome to read its form fields.')
    const scan = await chrome.runtime.sendMessage({ type: 'SCAN_FIELDS', tabId: activeTab.tabId })
    if (scan.error) throw new Error(scan.error)
    if (!scan.fields?.length) throw new Error('No blank, supported fields found on this page.')
    scannedFields = scan.fields
    statusText.textContent = `Checking ${scannedFields.length} fields against your indexed documents…`
    const response = await fetch('http://127.0.0.1:8000/api/autofill/suggest', {
      credentials: 'include', method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ fields: scannedFields }),
    })
    if (!response.ok) throw new Error(await readError(response))
    const payload = await response.json()
    suggestions = payload.suggestions || []
    renderSuggestions(suggestions, payload.citations || [])
    statusText.textContent = payload.message || `${suggestions.length} suggestions found. Review before filling.`
    applyButton.hidden = suggestions.length === 0
  } catch (error) {
    statusText.textContent = error.message || 'Could not connect to MyPrivateAI.'
  } finally {
    setBusy(false)
  }
}

function renderSuggestions(items, citations) {
  const sources = new Map(citations.map((item, index) => [index + 1, item]))
  const labels = new Map(scannedFields.map((field) => [field.id, field.label]))
  items.forEach((item) => {
    const source = item.source_refs.map((ref) => sources.get(ref)?.filename).filter(Boolean).join(', ')
    const card = document.createElement('div')
    card.className = 'field'
    card.innerHTML = `<label><input type="checkbox" checked data-field="${escapeAttribute(item.field_id)}"><span><strong>${escapeHTML(labels.get(item.field_id) || item.field_id)}</strong><span class="value">${escapeHTML(item.value)}</span><span class="source">${escapeHTML(source || 'Source document matched')}</span></span></label>`
    results.append(card)
  })
}

async function applySelected() {
  const chosen = [...results.querySelectorAll('input:checked')].map((input) => input.dataset.field)
  const values = Object.fromEntries(suggestions.filter((item) => chosen.includes(item.field_id))
    .map((item) => [item.field_id, item.value]))
  const result = await chrome.runtime.sendMessage({ type: 'APPLY_FIELDS', tabId: activeTab.tabId, values })
  statusText.textContent = result.error || `Filled ${result.filled} fields. Review the page before submitting.`
}

function sitePattern(pageUrl) {
  const url = new URL(pageUrl)
  if (!['http:', 'https:'].includes(url.protocol)) throw new Error('This page cannot be accessed by extensions.')
  return `${url.protocol}//${url.hostname}/*`
}

function setBusy(busy, message = '') {
  scanButton.disabled = busy
  applyButton.disabled = busy
  if (message) statusText.textContent = message
}

async function readError(response) {
  if (response.status === 429) {
    const seconds = Math.ceil(Number(response.headers.get('Retry-After')))
    const wait = seconds > 0 ? `in ${seconds} ${seconds === 1 ? 'second' : 'seconds'}` : 'shortly'
    return `Too many requests. Try again ${wait}.`
  }
  const payload = await response.json().catch(() => ({}))
  return payload.detail || `Local API returned ${response.status}.`
}

function escapeHTML(value) {
  return value.replace(/[&<>"']/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[char])
}

function escapeAttribute(value) { return escapeHTML(value) }

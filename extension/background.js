chrome.action.onClicked.addListener(openPanelForTab)

chrome.runtime.onMessage.addListener((message, sender, respond) => {
  if (!sender.url?.startsWith(chrome.runtime.getURL(''))) return
  if (message.type === 'GET_ACTIVE_TAB') {
    getActiveTab().then(respond).catch((error) => respond({ error: error.message }))
    return true
  }
  if (message.type !== 'SCAN_FIELDS' && message.type !== 'APPLY_FIELDS') return
  runOnTab(message).then(respond).catch((error) => respond({ error: error.message }))
  return true
})

function openPanelForTab(tab) {
  if (!tab.id || !tab.url) return
  const target = { tabId: tab.id, url: tab.url }
  Promise.all([
    chrome.storage.session.set({ myprivateAITargetTab: target }),
    chrome.sidePanel.open({ tabId: tab.id }),
  ]).catch((error) => console.error('Could not open MyPrivateAI panel.', error))
}

async function getActiveTab() {
  const stored = await chrome.storage.session.get('myprivateAITargetTab')
  const target = stored.myprivateAITargetTab
  if (!target?.tabId || !target.url) {
    throw new Error('Click the extension icon while your job page is active, then reopen the panel.')
  }
  return target
}

async function runOnTab(message) {
  const tabId = message.tabId
  if (!tabId) throw new Error('No active page found. Close and reopen the side panel on your job page.')
  await chrome.scripting.executeScript({ target: { tabId }, files: ['content.js'] })
  return chrome.tabs.sendMessage(tabId, message)
}

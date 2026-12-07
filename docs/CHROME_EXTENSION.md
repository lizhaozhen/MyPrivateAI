# Chrome Extension (English)

[中文版](CHROME_EXTENSION.zh-CN.md)

## First feature: job application autofill

The Manifest V3 extension opens a right-side panel. After the user clicks **Autofill**, Chrome asks for access to the current site the first time. The extension then reads supported blank fields from that page and sends their labels and types to the local API. The API searches indexed profile documents and asks the configured language model for grounded JSON suggestions. The panel shows suggested values and source filenames; the user selects which values to apply. It never submits the website form. The extension requests access to only the current site's host, and the grant can be revoked in Chrome's extension settings.

Passwords, files, hidden controls, buttons, checkboxes, and radio buttons are excluded. Existing values are not overwritten. The extension does not send the page URL or full page content.

The local API searches the local Chroma index. Field labels are sent to the configured embedding provider for retrieval; relevant excerpts are sent to the configured chat model, which may be hosted, to generate suggestions. Use an indexed resume/profile document first.

## Load for local development

Use the same Chrome profile to open MyPrivateAI at `http://127.0.0.1:5173` and upload and index a profile PDF. Find the unpacked extension ID on its Chrome extensions card. Set `MYPRIVATEAI_EXTENSION_ORIGIN` to `chrome-extension://<extension-id>` and restart the backend before using Autofill. The extension uses the local customer session. [Account setup](USER_ACCOUNTS.md)

1. Start MyPrivateAI with `docker compose up --build` so the backend is available at `http://127.0.0.1:8000`.
2. In Chrome, open `chrome://extensions` and enable **Developer mode**.
3. Select **Load unpacked** and choose this repository's `extension` directory.
4. If you previously installed a packaged `.crx`, remove that copy and use **Load unpacked** on this repository's `extension` folder. If you already loaded that folder unpacked, click **Reload** on its card.
5. Open a job application page, click the extension icon, then click **Autofill** in the side panel. Approve Chrome's current-site access prompt.
6. Review suggested values, choose **Fill selected fields**, and review the page before submitting it yourself.

This local loading flow does not require Chrome Web Store review. Publishing the extension to the store would require submission and review, a privacy policy, and disclosures about data handling.

## Troubleshooting

- If the panel says **No active page found** or **Cannot access this page**, make sure Chrome is running the unpacked version from this repository's `extension` folder. Then click the MyPrivateAI toolbar icon while the job page is active to open the panel for that tab.
- For extension errors, open `chrome://extensions`, select **Inspect views: service worker** for background errors, or right-click inside the side panel and choose **Inspect** for panel errors.
- If field scanning works but suggestions fail, confirm the local backend is running and that at least one profile document is indexed.

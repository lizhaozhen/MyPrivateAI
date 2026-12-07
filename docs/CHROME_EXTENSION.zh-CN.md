# Chrome 插件（中文版）

[English](CHROME_EXTENSION.md)

## 第一个功能：求职表单辅助填写

这个 Manifest V3 插件会在 Chrome 右侧打开侧边栏。用户点击 **Autofill** 后，Chrome 首次会询问是否允许插件访问当前网站。获准后，插件读取当前网页中支持且为空的表单字段，并把字段标签和类型发送到本地 API。API 检索已索引的个人资料，再让当前配置的大模型生成有资料依据的 JSON 建议。侧边栏展示建议和来源文件名；用户勾选后才填入网页。插件不会提交网站表单。插件只申请当前网站的权限，可在 Chrome 扩展设置中撤销。

插件跳过密码、文件、隐藏控件、按钮、复选框和单选框，不覆盖已有值，也不会发送网页 URL 或完整网页内容。

API 从本地 Chroma 索引检索相关资料片段。字段标签会发送给当前配置的 Embedding 服务进行检索；生成建议时，相关资料片段会发送给当前配置的聊天模型，模型可能运行在云端。建议先上传并索引简历或个人资料文件。

## 本地开发加载

用同一个 Chrome 浏览器配置访问 `http://127.0.0.1:5173`，上传并索引资料 PDF。在 Chrome 扩展卡片上找到未打包扩展的 ID。将 `MYPRIVATEAI_EXTENSION_ORIGIN` 设置为 `chrome-extension://<extension-id>`，重启后端后再使用 Autofill。扩展使用本地客户会话。 [账号配置](USER_ACCOUNTS.zh-CN.md)

1. 运行 `docker compose up --build`，确保后端地址为 `http://127.0.0.1:8000`。
2. 在 Chrome 打开 `chrome://extensions`，启用 **Developer mode**。
3. 点击 **Load unpacked**，选择仓库中的 `extension` 目录。
4. 如果之前通过 `.crx` 安装了打包版，请先移除旧副本，再用本仓库的 `extension` 文件夹执行 **Load unpacked**。如果之前已经加载了这个文件夹，则点击扩展卡片上的 **Reload**。
5. 打开求职申请页面，点击插件图标，再点击侧边栏中的 **Autofill**，并允许 Chrome 访问当前网站。
6. 检查建议，选择 **Fill selected fields**，最后自行核对网页并提交。

本地加载不需要 Chrome Web Store 审核。若要发布到商店，需要提交审核，并准备隐私政策和数据处理说明。

## 故障排查

- 如果侧边栏提示 **No active page found** 或 **Cannot access this page**，先确认 Chrome 正在运行本仓库 `extension` 文件夹中的未打包版本。然后在求职页面点击 MyPrivateAI 工具栏图标，让侧边栏绑定到这个标签页。
- 查看插件错误时，在 `chrome://extensions` 点击 **Inspect views: service worker** 检查后台；或在侧边栏内右键并选择 **Inspect** 检查界面。
- 如果字段扫描成功但没有建议，确认本地后端正在运行，并且至少有一份个人资料文档已完成索引。

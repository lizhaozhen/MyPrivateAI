# 访客与 OIDC 账号

[English](ACCOUNTS.md)

## 登录或继续以访客身份使用

首次成功保存 PDF 时创建访客客户。打开应用、准备上传或 PDF 被拒绝时，客户表没有变化。请使用同一个浏览器及网址，以便继续使用原有访客会话。访客会话最长一年，待上传会话在 15 分钟后过期。登录前清除会话 Cookie 会失去该浏览器对访客文档库的访问。

配置 Google 后，点击右上角的 **Sign in with Google** 会直接前往 Google 登录。配置其他 OIDC 提供商时，点击 **Sign in** 会直接前往该提供商。访客使用新的 OIDC 身份登录时会保留访客文档库。如果该身份已归属其他客户，可以通过另一个浏览器配置登录已有账号，同时保留原访客文档库。OIDC 未配置时，**Sign in** 会说明当前的访客模式。注册用户会话最长 30 天，**Sign out** 会撤销当前会话。

托管版会在登录和上传前展示以下提示。

> MyPrivateAI 是个人实验项目。公开托管版按现状提供，服务可能中断，数据安全和恢复无保证。请仅上传虚构或脱敏的测试文件，避免上传真实账单、身份证件或其他敏感资料。

## 存储和访问

| 表 | 用途 |
| --- | --- |
| `customers` | 固定的客户 ID、访客或注册状态、创建与注册时间 |
| `customer_oidc_identities` | 将唯一的 OIDC 发行者与主体标识绑定到一个客户 |
| `customer_sessions` | 会话凭据哈希、已分配的客户、过期时间和撤销时间 |
| `documents` | 将 PDF、文本切片和关联信用卡记录归到所属客户 |
| `billing_categories` | 每个客户独立保存一份分类名称和商户规则 |

FastAPI 通过 HTTP-only Cookie 确认当前客户，对列表、删除、索引、账单修改、问答和求职自动填表应用同一份数据归属。PostgreSQL 的 pgvector 查询按文档所有者过滤。本地 Chroma 查询前从 SQLite 获取当前客户的文档 ID 作为过滤条件，旧文档库导入后也适用。浏览器写操作须来自已配置的来源。HTTPS 部署使用 Secure Cookie。

## API 限流和并发上限

FastAPI 在读取请求体前检查共享额度。SlowAPI 提供速率计数器，API 中间件控制并发。上传和处理请求若带有有效的客户会话，中间件还会按已验证的客户 ID 检查额度。到达这些检查的请求即使最终失败，也可能计入额度。健康检查、就绪检查和 `OPTIONS` 请求免于限流。

| 请求 | 每个后端进程每分钟 | 每个客户每分钟 | 每个进程并发数 |
| --- | ---: | ---: | ---: |
| 准备访客会话、发起 OIDC 登录、处理登录回调 | 30 | — | — |
| 上传 PDF，含上传并分析 | 18 | 6 | 2 |
| 分析 PDF、索引、搜索、问答、发送助手消息、生成自动填表建议 | 30 | 10 | 2 |
| 其他 API 请求，含退出登录 | 300 | — | — |

上传并分析同时使用两组额度。一条助手消息可能触发多次模型调用，因此计入处理额度；确认或取消操作卡片计入其他 API 请求额度。访客首次上传和没有有效客户会话的请求计入共享额度。超限返回 `429`，并通过 `Retry-After` 告知等待秒数。网页应用和 Chrome 扩展会显示该等待时间，而不是笼统的错误信息。HTTP 日志记录触发限流的分组，不包含会话凭据或客户 ID。计数器使用后端进程内存中的固定一分钟窗口，进程重启后清零。请求共享进程额度，与转发 IP 请求头无关。如果增加工作进程或副本，请使用共享限流器来执行全服务统一额度。

## 启用 OIDC

使用一个支持授权码流程和 PKCE 的保密型 OIDC Web 客户端。向身份提供商注册浏览器所用网址的回调。本地测试例如 `http://127.0.0.1:5173/api/auth/callback`，托管版例如 `https://your-app.example/api/auth/callback`。登录流程中保持主机地址一致，并确认提供商接受该回调。后端校验已签名的 ID Token，以发行者与主体标识识别账号。 [Authlib Web 客户端文档](https://docs.authlib.org/en/stable/oauth2/client/web/index.html)

| 后端配置项 | 值 |
| --- | --- |
| `MYPRIVATEAI_PUBLIC_ORIGIN` | 浏览器访问的来源，例如 `http://127.0.0.1:5173`。Azure 要求使用 HTTPS。 |
| `MYPRIVATEAI_OIDC_DISCOVERY_URL` | 身份提供商的 HTTPS OpenID Connect 发现地址 |
| `MYPRIVATEAI_OIDC_CLIENT_ID` | OIDC Web 客户端 ID |
| `MYPRIVATEAI_OIDC_CLIENT_SECRET` | 身份提供商为该客户端签发的凭据 |
| `MYPRIVATEAI_OIDC_STATE_SECRET` | 至少 32 字符的私密随机值，用于短期登录状态 Cookie |

OIDC 配置留空即可在本地以访客身份使用。Azure 部署时，设置 GitHub 变量 `AZURE_BACKEND_OIDC_DISCOVERY_URL` 和 `AZURE_BACKEND_OIDC_CLIENT_ID`，并在后端 Key Vault 中创建 `oidc-client-secret` 和 `oidc-state-secret`。已有 Azure 实例升级时，先应用基础设施配置，再部署支持客户账号的后端镜像。基础设施部署默认使用前端 Container App 域名。使用自定义 HTTPS 域名时设置 `AZURE_BACKEND_PUBLIC_ORIGIN`。 [Azure 后端部署](../deployment/AZURE_BACKEND.zh-CN.md)

## 分配旧实例的数据

升级前一起备份数据库和 PDF 存储。旧文档和分类规则会先转入无法登录的客户，等待管理员指定归属。原 PDF 路径和文档 ID 会继续使用。在目标浏览器登录或上传一份虚构 PDF 来创建接收客户。在建立自定义分类前，通过应用同源的 `/api/me` 查看其 ID。使用连接到该数据库的后端环境执行一次分配命令，传入目标客户 ID。

```sh
python -m app.customers.legacy <customer-id>
```

在 Azure 上，使用已授权且接入应用数据库的后端控制台或等效环境。若来源和目标都有已保存的分类设置，命令会退出，数据归属保持不变。分配后在接收方浏览器检查文档列表、账单分类和索引检索。

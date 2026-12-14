# AskMe

一个单箱主的匿名提问箱。访客无需账号，问题提交后只有箱主能看到。发布回答时，问题和回答一起公开。箱主可以修改回答、隐藏、恢复或删除问题，也可以关闭新提问。

编辑器默认只显示 Markdown 源码。打开预览后，桌面端左右分栏，窄屏上下排列。提问和回答共用同一套渲染器，支持表格、代码高亮、`$...$` 行内公式和 `$$...$$` 独立公式。预览在浏览器中运行，不会提交草稿。数学排版使用 KaTeX，支持其实现的 LaTeX 语法。

界面沿用 [blog-rs](https://github.com/leverimmy/blog-rs) 的配色、字体和双栏布局。默认头像取自原博客的 `content/gallery/misc/avatar.jpg`，本地副本在 `static/art/avatar.jpg`。箱主在设置页上传的头像优先显示。构建和运行均无需访问博客仓库。

## 本地运行

本地开发需要 Python 3、uv、Node.js 22 或更高版本、npm 和 Make。项目用 `.python-version` 指定 Python 3.12。

```sh
make setup
make owner
make dev
```

打开 [本地提问箱](http://127.0.0.1:8000/)。第一次运行 `make owner` 时，在终端为箱主设置密码。以后执行同一命令可以重置密码。账号取自 `config/.env` 中的 `OWNER_USERNAME`，默认是 `leverimmy`。没有默认密码、公开注册入口或通用管理后台。

- `/` 展示已回答且未隐藏的问答，按首次发布回答的时间倒序排列。搜索只匹配公开的问题和回答。
- `/new` 是匿名提问页。点击首页搜索框左侧的「＋」进入，点击左上角的「← 返回」回到列表，保留关键词和页码。匿名发送后返回首页并显示确认提示。
- `/q/<uuid>/` 是单条问题的固定链接。未回答或已隐藏的问题对访客返回 404。
- `/login/` 登录后进入收件箱。`/inbox/`、`/inbox/answered/` 和 `/inbox/hidden/` 分别展示待回答、已回答和已隐藏的问题，只有箱主可以访问。
- `/settings/` 可修改昵称、头像、简介、输入框提示、接收开关，也可以退出登录。

## 配置

运行 `make init` 会从 [config/.env.example](config/.env.example) 生成 `config/.env` 和随机密钥。已有文件会保留。`make setup` 与 `make up` 已包含这个步骤。每台机器单独生成自己的配置，`config/.env` 不进入 Git 或镜像。

| 配置项 | 用途 |
| --- | --- |
| `DOMAIN` | 网站域名，默认 `ask.leverimmy.top`，不带协议或路径 |
| `BLOG_URL` | 顶栏和页脚的博客地址，默认 `https://leverimmy.top/`。留空可隐藏博客入口 |
| `WEB_PORT` | Compose 发布到 `127.0.0.1` 的端口，默认 `8000` |
| `WEB_WORKERS` | Gunicorn 工作进程数，默认 `2` |
| `DEV_BIND`、`DEV_PORT` | 开发服务器监听地址和端口，默认仅本机可访问 |
| `SECRET_KEY` | Django 密钥。生产环境需要至少 50 个字符 |
| `OWNER_USERNAME` | 唯一允许登录的超级用户。更改后要为新用户名执行箱主初始化命令 |
| `TIME_ZONE` | 页面时区，默认 `Asia/Shanghai` |
| `ASK_LIMIT`、`LOGIN_LIMIT` | 每个来源在一个 10 分钟窗口内的提交次数上限，默认分别为 5 和 10 |
| `IMAGE_REGISTRY` | Docker 官方镜像仓库，默认 `docker.io`。连接困难时可使用 `mirror.gcr.io` |

个人资料与开关保存在数据库中，和服务器配置分开。若调整了环境变量，重新启动开发服务或在服务器上重新执行 `make up`。

## 服务器部署

服务器需安装 Docker、Compose、Python 3 和 Make。Compose 只运行 Web 服务，默认监听宿主机的 `127.0.0.1:8000`。生产环境的域名解析、HTTPS 和反向代理由服务器单独管理。

### 启动提问箱

在本地项目根目录上传部署包，然后登录服务器。

```sh
scp .cache/askme.tar.gz leverimmy.top:askme.tar.gz
ssh leverimmy.top
```

首次部署在服务器上解压到新的 `~/askme` 目录。已有部署请先备份数据库和原有配置。

```sh
mkdir ~/askme && tar -xzf ~/askme.tar.gz -C ~/askme --strip-components=1
cd ~/askme
make init
```

检查 `config/.env` 中的 `DOMAIN`、`OWNER_USERNAME` 和 `WEB_PORT`。若 8000 已被其他服务占用，换成空闲端口。然后启动服务，等待日志中出现 Gunicorn 的 `Listening at`。

```sh
make up
docker compose --env-file config/.env ps
docker compose --env-file config/.env logs --tail 30 web
```

服务就绪后，在项目目录测试本机响应并设置箱主密码。如果修改过域名或端口，同步替换下面的值。

```sh
curl -I -H 'Host: ask.leverimmy.top' -H 'X-Forwarded-Proto: https' http://127.0.0.1:8000/
make server-owner
```

`make up` 构建资源、执行数据库迁移并启动 Gunicorn。本机检查应返回 200。`make server-owner` 按配置的用户名创建箱主，默认用户名为 `leverimmy`。在终端输入两次密码，日后用同一命令重设密码。开发库和容器库彼此独立。启用 HTTPS 后访问 `/login/`。

更新时先备份数据，再在新代码目录下用相同的 Compose 项目名运行 `make up`。`make down` 停止服务并保留数据卷。

### 备份

本地数据库是 `data/askme.sqlite3`。生产数据库和头像位于 `questions` 数据卷内。可以在低峰时短暂停止 Web 容器，复制数据库后再启动。

```sh
mkdir -p backups
docker compose --env-file config/.env stop web
docker compose --env-file config/.env cp web:/app/data/askme.sqlite3 "backups/askme-$(date +%Y%m%d-%H%M%S).sqlite3"
docker compose --env-file config/.env start web
```

备份包含账号信息和隐藏内容，请妥善保存。另行保管 `config/.env`，避免执行会删除数据卷的 `down -v`。

## 公开范围与隐私

- 待回答的问题仅箱主可见。恢复隐藏的问题时，已有回答的问答恢复公开，未回答的问题移回待回答。删除会同时移除回答。
- 两分钟内重复提交相同问题会收到相同的成功提示，未隐藏的重复问题只保留一份。
- 问题记录不包含提问者账号、IP 或浏览器信息。限流使用密钥和来源地址生成短时摘要，按窗口轮换，在下一次限流检查时清理过期记录。
- 生产环境依赖反向代理传递正确的 `Host` 并覆盖 `X-Forwarded-Proto` 和 `X-Real-IP`。若再添加 CDN 或上游代理，需要同步调整可信来源配置，否则多位访客可能共享额度。部署环境及上游服务的日志策略会影响匿名性。
- Markdown 不执行原始 HTML，不自动加载用户嵌入的外部图片。脚本、字体和样式均随服务部署。

## 开发和验证

| 命令 | 用途 |
| --- | --- |
| `make build` | 修改 JavaScript 或 CSS 后重新构建浏览器资源。只修改 Django 模板时无需构建 |
| `make test` | 构建资源，执行 Django 和 Node 单元测试 |
| `make check` | 检查 Ruff、Prettier、数据库迁移、Django 生产设置和 Compose 配置 |
| `npx playwright install chromium` | 首次运行端到端测试前安装 Chromium |
| `make e2e` | 使用临时数据库运行桌面、移动端和完整问答流程测试 |
| `.venv/bin/ruff format .`、`npm run format` | 格式化 Python 和前端代码 |

`make check` 中 Django 的 `security.W005` 和 `security.W021` 提醒涉及子域名与 HSTS 预加载。当前配置仅为本域名启用 HSTS，不扩大到下级域名，也不声明预加载。

- `box/` 管理数据模型、表单、访问权限、查询和限流，测试在 `box/tests/`。
- `templates/parts/` 提供共用编辑器、列表和问答卡片。
- `frontend/` 存放浏览器交互与 Markdown 渲染。页面样式在 `site.css`，问答正文和预览共用 `markdown.css`。esbuild 将资源打包到 `static/dist/`。
- `config/` 存放 Django 设置、Web 服务启动脚本和浏览器测试配置。
- `e2e/` 存放 Playwright 测试与独立的本地测试服务器。若测试端口被占用，可通过 `E2E_PORT` 指定其他端口。

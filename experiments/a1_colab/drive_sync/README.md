# 从 Mac 设置 Colab 自动上传到 Google Drive

你在自己的浏览器里用 Google 账号授权 Apps Script 一次。现有 Colab 会话用一个专用上传密钥提交回执，Apps Script 将文件写进你指定的私有文件夹。结果从 Colab 直达 Drive，Mac 上只保存配置和查看状态。

## 1. 准备 Drive 文件夹和 Apps Script

1. 用你自己的账号打开 [Google Drive](https://drive.google.com/)，在「我的云端硬盘」下新建 `ICML-Colab-Receipts` 文件夹。保持文件夹私有。打开它，记下地址中 `/folders/` 后的文件夹 ID，省略 `?` 后的参数。
2. 用同一账号打开 [Apps Script](https://script.google.com/home)，新建项目，命名 `ICML Colab Receipts`。
3. 在 Mac 的终端粘贴下面两行。把剪贴板里的代码粘贴进 Apps Script 的 `Code.gs`，替换编辑器自带的示例，然后保存。

```zsh
cd /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/a1_colab/drive_sync
pbcopy < Code.gs
```

## 2. 配置密钥并在浏览器授权

1. 在 Apps Script 左侧打开「项目设置 / Project Settings」。在「脚本属性 / Script Properties」添加 `DRIVE_FOLDER_ID`，填写刚才取到的文件夹 ID。
2. 在同一个 Mac 终端运行下面这行。它把专用上传密钥复制到剪贴板，并保存到你 Mac 上的私有配置文件。

```zsh
python3 sync_receipts.py key
```

3. 在「脚本属性」再加一项 `UPLOAD_KEY`，把剪贴板内容粘贴到值里。保存两项属性。密钥留在这个属性和上传器的配置中。
4. 点击「部署 / Deploy → 新建部署 / New deployment」，类型选「网页应用 / Web app」。执行身份选「我 / Me」，访问权限选 **「任何人 / Anyone」**，即允许未登录的客户端提交请求。上传入口会验证请求签名，Drive 文件夹保持私有。
5. 点击「部署」，按提示用你的账号授权 Drive。脚本使用 `DriveApp`，授权页面会列出 Drive 权限。代码的写入位置固定为 `DRIVE_FOLDER_ID`。复制部署结果里以 `/exec` 结尾的网页应用网址。

Google 的部署界面和脚本属性说明见 [网页应用](https://developers.google.com/apps-script/guides/web) 和 [脚本属性](https://developers.google.com/apps-script/guides/properties#manage_script_properties_manually)。

## 3. 从 Mac 测试一次，再接到已有的 W1 会话

```zsh
python3 sync_receipts.py setup
```

粘贴 `/exec` 网址并按回车。看到 `Drive 已确认 drive-sync-test-….json` 后，在 Drive 文件夹刷新一次，确认有这条测试回执。重复测试会复用同一个文件。

确认后在同一个 Mac 终端运行两条命令。

```zsh
python3 sync_receipts.py start --session a1-math
python3 sync_receipts.py status --session a1-math
```

`start` 连接已有的 `a1-math` 会话，从实例先发同一条测试回执。连接和写入都成功后，才启动独立的同步进程。它立即补扫 `/content/a1-w1-receipts/`，之后每轮间隔 5 分钟。每个回执保留原始 JSON，用 SHA-256 校验，重试同一份回执时复用云盘中的文件。`status` 只显示最近的上传状态。

同步范围是已经完成的 W1 JSON 回执，单文件上限 2 MiB。同步在 Colab 实例上执行，可在 Mac 离线时继续。当前 W1 的后续实验组仍由 Mac 上的队列启动。实例被回收后，Drive 已确认的文件继续保留。

## 暂停同步或换实例

在同一个 Mac 终端运行下面这行，只停止同步进程，W1 继续跑。

```zsh
python3 sync_receipts.py pause --session a1-math
```

恢复时再运行 `start`。换到另一个已经分配的 Colab 实例时，把 `--session a1-math` 改成新会话名。Apps Script 的授权可以继续用。要撤销上传入口，在 Apps Script 的「管理部署」中归档网页应用部署。

如果 `setup` 返回网页而非 JSON，核对 `/exec` 地址和「任何人」访问权限。`signature_mismatch` 表示两端密钥不同，重新运行 `key`，把复制出的同一把密钥写进 `UPLOAD_KEY`。`drive_write_failed` 时核对 Drive 文件夹 ID 和部署账号的写权限。若 Google Workspace 管理员禁止未登录访问，这个网页应用部署方式需要改用允许该访问设置的个人账号。

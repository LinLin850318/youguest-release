# youguest-release · YouGuest 更新服务

这个仓库只做一件事：**把更新配置和发行版放在同一个地方**，应用直接从这里取。

```
config/ort-ui.json     ← 应用读的更新配置（版本号、下载链接、更新说明、SHA-256）
tools/publish.py       ← 发布脚本：传 APK 到本仓 Releases 并回写配置
Releases               ← 每个版本的 APK 挂在这里
```

## 应用侧怎么读

`UpdateService` 按顺序尝试四个源，第一个解析成功就用：

1. `raw.githubusercontent.com/LinLin850318/youguest-release/main/config/ort-ui.json`
2. `cdn.jsdelivr.net/gh/LinLin850318/youguest-release@main/config/ort-ui.json`
3. `raw.githubusercontent.com/LinLin850318/ort-ui/main/config/ort-ui.json`（主仓库镜像）
4. `gitee.com/Xie-2010/MoYun-UpdateService/raw/master/config/ort-ui.json`（国内兜底）

## 当前发布的版本

| 字段 | 值 |
| --- | --- |
| versionName | `0.0.1` |
| versionCode | `173` |
| 客机 | Ubuntu 24.04 **amd64** 桌面版，内置 88 MB，经 Box64 转换 |
| APK | 147,492,052 B · sha256 `255c98a7ac8dabdb87bf582447744a1efc32df089e73ec984acea951765fed13` |

`config/ort-ui.json` 里对应用户能看到的三个字段：

- `describe` — 应用「关于/更新」卡片上的一句话，现在是"PRoot + Box64 跑 x86_64 Ubuntu 24.04 桌面"；
- `title` / `versionName` — 卡片标题与版本；
- `changelog` — 展开后显示的更新说明（Markdown），直接抄 `CHANGELOG-0.0.1.md`。

注意 `versionCode` 是**唯一**的比较依据：配置里的值比手机上的小，应用就只显示"已最新"，
这也是之前在真机上看到 "0.0.1（vc171）已最新"、配置却停在 0.0.9（vc164）的原因。

## 发一版

```bash
GH_TOKEN=xxx python3 tools/publish.py \
  --version-name 0.0.4 --version-code 159 \
  --apk ../YouGuest-0.0.4-vc159-arm64.apk \
  --notes-file ../CHANGELOG-0.0.4.md
```

脚本会：建 tag → 建 Release → 传 APK → 计算 SHA-256 → 用 Contents API 回写
`config/ort-ui.json`（默认分支直接提交，不需要本地 git）。

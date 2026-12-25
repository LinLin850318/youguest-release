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

## 发一版

```bash
GH_TOKEN=xxx python3 tools/publish.py \
  --version-name 0.0.4 --version-code 159 \
  --apk ../YouGuest-0.0.4-vc159-arm64.apk \
  --notes-file ../CHANGELOG-0.0.4.md
```

脚本会：建 tag → 建 Release → 传 APK → 计算 SHA-256 → 用 Contents API 回写
`config/ort-ui.json`（默认分支直接提交，不需要本地 git）。

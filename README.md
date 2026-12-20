# 专为 ChatGPT 设计的简单主题

一款轻量、零修改、开箱即用的 **Windows 版 ChatGPT 桌面端白发龙娘主题**。  
无需破解客户端、无需修改 `WindowsApps` 权限、不开放任何本地网络端口，也不依赖 Codex 模式——在纯 **ChatGPT 对话界面** 即可直接生效。

## 效果特点

- **全屏浅透龙娘背景**：采用 `mix-blend-mode` 柔和融合，绕过客户端多层纯白容器遮挡，浅色与深色模式均保持文字清晰锐利。
- **输入框上方 Q 版小龙娘**：
  - 默认停靠在「ChatGPT 可能会出错……」提示语左侧，不遮挡文字；
  - 支持**鼠标按住沿输入框左右拖动**，自动记住你的位置；
  - **点击互动**：触发软萌弹跳、星光特效与简短悄悄话气泡；
  - **思考姿态**：检测到 GPT 正在生成回复时，自动切换为托腮思考立绘并亮起淡紫「思考中…」徽章。
- **零侵入 & 随时回退**：通过本地匿名管道（`--remote-debugging-pipe`）注入，退出后用原版 ChatGPT 图标打开即恢复官方界面。

## 环境要求

- Windows 10 / 11
- 微软商店版 ChatGPT / Codex 桌面端（Microsoft Store）
- Python 3.10 或更新版本（含 `pythonw.exe`，零第三方依赖，无需 `pip install`）

## 快速开始（2 步）

1. 下载或克隆本仓库到本地任意长期保留的目录（例如 `E:\chatgpt-simple-theme`）。
2. 双击目录里的 **`一键安装桌面快捷方式.cmd`**，自动在桌面生成 **`白龙 ChatGPT`** 快捷方式。
3. 双击桌面上的 **`白龙 ChatGPT`** 即可启动！如果当前 ChatGPT 已在运行，按提示点「是」会自动重启并加载主题。

### 命令行自检（可选）

```powershell
python -B launcher.py --check
```

看到 `INJECTED OK` 即说明环境与注入链路正常。

## 自定义背景与参数

编辑 `config.json` 即可轻松换成你自己的图片或调整显示效果：

```json
{
  "wallpaper": "assets/white-dragon-wallpaper.jpg",
  "chibi_pet": "assets/chibi-dragon.png",
  "chibi_think": "assets/chibi-dragon-think.png",
  "chibi_width_px": 72,
  "default_chibi_ratio": 0.335,
  "light_wallpaper_opacity": 0.32,
  "dark_wallpaper_opacity": 0.34
}
```

- `wallpaper`：背景图路径（支持相对路径或绝对路径，支持 JPG / PNG / WebP）。
- `light_wallpaper_opacity` / `dark_wallpaper_opacity`：浅色 / 深色模式下的背景融合强度（推荐 `0.22`–`0.40`）。
- `chibi_width_px`：输入框上方 Q 版小龙娘的宽度（像素）。

## 卸载与恢复

- 想临时回到官方界面：从系统托盘退出 ChatGPT，用原版图标打开即可。
- 想彻底移除快捷方式：双击 **`移除桌面快捷方式.cmd`**，再删除本文件夹即可。

## 许可证

代码采用 [MIT License](LICENSE)。

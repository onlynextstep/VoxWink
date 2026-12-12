# VoxWink · 在 Blender 里用 iPhone 驱动栗籽人模

先看史蒂夫眨眼、皱眉、说话，再切到自己的实时表情。只驱动脸，不抢头部和身体控制权。无需安装额外的 Python、电脑端转发器或动捕摄像头。

[English](README.md) · [下载 Windows 体验包](https://github.com/onlynextstep/VoxWink/releases/latest/download/VoxWink.zip) · [全部版本](https://github.com/onlynextstep/VoxWink/releases)

![ChestnutMC 史蒂夫在 Blender 中演示单眼眨眼、眉间收拢和说话口型](docs/expressions.gif)

上图是用真实骨架渲染的**合成表情演示**。左侧指示条和右侧人模使用同一组参数，不是手机实录。

## 先选一个入口

请先安装 **Blender 4.5 LTS**。只需选一种方式，不要把 GitHub 自动生成的源码包当作插件安装。

- **第一次体验（Windows）：** [下载 VoxWink.zip](https://github.com/onlynextstep/VoxWink/releases/latest/download/VoxWink.zip)，完整解压，双击 **Try VoxWink.cmd**，按 **1**。首次从[栗籽人模作者仓库](https://github.com/chestnuti/ChestnutMC_Rig)下载约 7 MB 的人模和 Steve 皮肤。核对哈希后缓存在用户目录的 `.voxwink/chestnut-1.2.2`。首屏若暂时是灰色，请等待 Blender 编译材质。
- **已有 Blender 工程：** [下载 voxwink-0.1.0.zip](https://github.com/onlynextstep/VoxWink/releases/download/v0.1.0/voxwink-0.1.0.zip)，**不解压**。Blender「编辑 → 偏好设置 → 获取扩展 → 右上角菜单 → 从磁盘安装」，选 ZIP，确认已启用。3D 视图按 **N**，打开 **VoxWink**。选中栗籽 V3 骨架或有 ARKit 形态键的网格，点击「离线预览表情」。

Windows 启动器按 **2** 可以选自己的可信工程副本，也可把副本拖到启动器上。用工厂布局启动，不永久安装插件，不加载工程内的自动脚本。按 **3** 是完全离线的小狐狸 Pip，仅是可选示例，无需手机或额外模型。Pip 会新建场景，返回后仍保留该场景，建议在空白文件中试用。

## 换成自己的表情

1. iPhone 打开 [iFacialMocap](https://www.ifacialmocap.com/)，允许本地网络访问并保持前台。手机和电脑连接同一可信局域网。手机 App 需另备，可能收费。
2. 如果正在离线演示，点击 **Stop & restore（停止并还原）**。需要时在「偏好设置 → 系统」开启「允许在线访问」。启动器的临时开关影响本次 Blender 会话，不只影响本插件。
3. 在 **Phone IP** 填 App 显示的**手机 IPv4**，点击 **Connect iPhone**。看到 Tracking 后，睁眼、自然闭嘴，点击 **Calibrate neutral**，保持约一秒，直到校准完成。
4. 试单眼眨眼、蹙眉、嘴巴左右移动和说话。结束时按 **Stop & restore**。请停止后再修改、删除或保存模型。

## 效果与限制

- **栗籽 V3：** 32 个既有控制器，支持眼睑与睫毛跟随、视线、眉形与眉间收拢、嘴角、嘴部横移、唇齿协调。上牙相对稳定，下牙随下颌，微笑时上唇抬高。不是所有 52 个输入都有独立效果。
- **通用模型：** 匹配一个网格上已有的 ARKit 相对形态键，例如 `jawOpen`、`eyeBlinkLeft` 或 `eyeBlink.L`。不自动绑骨。拒绝重复命名、只读、共享数据及被驱动或已有动画的匹配通道。
- **范围：** 不转头、不动身体、不做音频口型、不自动插关键帧。仅在 Windows、Blender 4.5.12 做过本版验证。自动回环测试不能替代真人设备实测。

## 常见问题

| 现象 | 处理 |
| --- | --- |
| 一直等待手机 | 核对手机 IP、App 前台、本地网络权限。排除访客 Wi-Fi 隔离和 VPN 路由。检查可信局域网内 Blender 的 UDP 49983 接收权限，不需要公网端口转发。 |
| 端口被占用 | 退出其他面捕接收器，包括旧的转发程序。 |
| 有动作，但不是自己的 | 面板若显示 Offline demo，就是演示。先停止，再连接手机。 |
| 校准一直不结束 | 保持睁眼和自然闭嘴。大幅张嘴、眨眼或掉线会打断采样。 |
| 自备模型只有灰色 | 切换到材质预览，等待着色器编译；再核对是否缺贴图。 |
| 启动器找不到 Blender | 安装 4.5 LTS，或将环境变量 `VOXWINK_BLENDER` 指向 blender.exe。 |
| 下载示例失败 | 检查能否访问 raw.githubusercontent.com。不要跳过哈希检查；可以改用本地模型或离线示例。 |

面板 pkt/s 是最近一秒收取的有效数据包数，不是显示帧率。短暂断流时保持姿势，随后淡回中性并重试。UDP 数据未加密，仅限可信网络。插件不录制影像、声音或原始面部帧；Blender 自身的保存、撤销及恢复功能独立存在。请在副本上测试，不要覆盖原工程。

[技术细节](docs/guide.md) · [开源许可](LICENSE) · [第三方说明](NOTICE.md)。感谢 Chestnut_i 与 iFacialMocap 开发者。未随包分发第三方人模、皮肤和手机 App。本项目不是 Minecraft 官方产品，未获 Mojang 或 Microsoft 批准，亦无关联。

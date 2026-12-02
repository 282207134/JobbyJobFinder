# Jobby · Flutter 求职招聘 App

Jobby 将求职端和招聘端放在同一个 Flutter Android 应用中。设计源是 Pixso 的「Jobby」文件，应用包含 Candidate 区的 121 个画板和 Employer 区的 53 个画板。StyleGuide 中的字体、颜色和组件样式用于两端界面。

## 主要界面

| 求职首页 | 岗位匹配 | 职位详情 |
| --- | --- | --- |
| ![求职首页](docs/screenshots/164-2084.webp) | ![岗位匹配](docs/screenshots/320-4938.webp) | ![职位详情](docs/screenshots/231-3675.webp) |

| 招聘工作台 | 招聘岗位管理 | 候选人管理 |
| --- | --- | --- |
| ![招聘工作台](docs/screenshots/128-3119.webp) | ![招聘岗位管理](docs/screenshots/175-2686.webp) | ![候选人管理](docs/screenshots/602-9397.webp) |

这些截图来自现有 Android 模拟器上的 Flutter 渲染。完整截图按设计区域和画板编号索引。同名画板保留独立条目，便于定位表单、弹窗和选中态。长页面截图展示首屏，应用内可继续向下滚动。[全部界面截图](docs/SCREENS.md)

## 操作入口

- 启动后完成引导，或点击 **Skip** 前往登录页。选择 **Continue as Guest** 后可进入 Candidate 或 Employer。登录演示接受有效格式的邮箱或电话号码，以及至少六个字符的密码。
- 点击求职首页头像或招聘工作台的公司标识可切换角色。账户页也可通过 **Change account** 打开角色选择。
- 角色选择里的 **Design screens** 支持按名称、角色或 Pixso 画板编号检索。可以直接查看键盘、弹窗和表单校验等独立画板。

| 模块 | 可操作的本地流程 |
| --- | --- |
| 求职端 | 岗位匹配和条件页、搜索入口、职位详情、收藏状态、CV 投递演示、个人资料、聊天、答题 |
| 招聘端 | 工作台、岗位状态、候选人详情与操作、发布岗位、套餐和付款预览、公司资料、聊天 |
| 共用 | 引导、账户输入、角色切换、底部导航、返回和长页面滚动 |

## 项目结构

~~~text
JobbyJobFinder/
├─ lib/
│  ├─ main.dart          # 应用入口、主题、角色切换、页面操作
│  ├─ design.dart        # 画板、布局尺寸和控件的数据模型
│  ├─ session.dart       # 导航历史和本地演示状态
│  └─ screen_view.dart   # Flutter 渲染、可编辑表单、点击和滚动
├─ assets/
│  ├─ design/            # 画板索引、矢量图层和复用的底部栏
│  └─ fonts/             # Epilogue 字体和许可
├─ android/              # Android 构建、启动和安装配置
├─ docs/
│  ├─ SCREENS.md          # Pixso 画板与模拟器截图索引
│  └─ screenshots/       # 逐页 Flutter 截图
└─ tool/
   ├─ prepare_design.py  # 从设计导出整理画板和控件坐标
   ├─ svg_compat.py      # 转换图片填充以供 Flutter 渲染
   ├─ capture.dart       # 在 Flutter 上加载并截图每个画板
   └─ capture.ps1        # 在现有设备运行截图入口并导出 WebP
~~~

## 架构

**DesignCatalog** 从 screens.json 加载以 Pixso 画板 ID 为索引的界面定义。每条定义包含画板尺寸、矢量资源、底部栏和可交互控件的区域。**DesignScreenView** 按可用宽度布局，使用 Flutter 的滚动容器、输入组件、语义按钮和触摸事件完成交互。导出的 SVG 保留插图、图标和设计排版，长画板的内容和底部导航分别布局。

**JobbySession** 集中维护角色、返回历史、表单输入、收藏、投递和消息。**JobbyApp** 读取当前画板与操作，并调用会话更新状态。账号、支付、CV、通话、岗位和消息使用本地演示数据。演示操作保留在本次运行内。

设计数据和画板资源均通过 Pixso MCP 取得。其中 136 个画板使用 SVG，另有 38 个画板使用同一节点的图像导出。表单、滚动和交互由 Flutter 提供。导入阶段压缩图片填充并复用底部栏，应用运行时使用 Flutter 与 flutter_svg。

## 运行与截图

本项目按 Android 工程交付。以下命令使用已连接的 Android 11 x64 模拟器。

~~~powershell
flutter pub get
flutter analyze
flutter run -d 127.0.0.1:5555
~~~

已使用 Flutter 3.47.7 / Dart 3.13.5 验证 Android 构建和静态分析，并检查 174 张截图及 README 中的图片链接。模拟器实测了引导、密码重置入口、访客角色切换、岗位列表与检索入口、收藏、聊天详情、招聘岗位状态和候选人详情。

复拍所有画板需要 Python 与 Pillow。脚本复用指定设备，截图绘制在 375 × 812 的逻辑画布上，输出 750 × 1624 的 WebP 文件，随后恢复设备显示配置。

~~~powershell
pwsh -File tool/capture.ps1 -Device 127.0.0.1:5555
flutter run -d 127.0.0.1:5555
~~~

README 的截图并排展示方式参考了 StreameroStreaming 的说明文档。[截图排版参考](https://github.com/282207134/StreameroStreaming/blob/main/README.md)

# JCY D2R MOD 控制器 - 项目指南

> 本文档面向需要阅读、修改或维护本项目的 AI 编码助手。项目注释与文档主要以中文编写，因此本指南采用中文。

## 项目概述

本项目是 **《暗黑破坏神 II：狱火重生》（Diablo II Resurrected，简称 D2R）** 的一款玩家 MOD 配置控制器，项目代号为 **jcy**。

控制器是一个 Windows 桌面 GUI 程序，用于让玩家通过图形界面开关、调整 MOD 的各项视觉效果与游戏设定，并将配置写入 MOD 文件目录（`jcy.mpq`）。程序同时集成了：

- **MOD 配置器**：调整本地化、环境指引、角色技能、装备显示、怪物配置、符文/物品提醒等。
- **素材管理器**：从网络下载可选素材包（皮肤、字体、模型等），解压并应用到 MOD 目录。
- **D2R 多开器**：管理多个游戏账号，支持一键多开、窗口/静音参数、杀进程等。

程序发行形态为一个可执行文件 `jcy 控制器.exe`，必须放在 `Diablo II Resurrected/Mods/jcy/` 目录内运行。源码可在 GitHub 仓库 `https://github.com/jcymeow/jcy` 获取。

## 技术栈

- **语言**：Python 3
- **GUI 框架**：标准库 `tkinter` + `ttk`
- **主要第三方依赖**：
  - `Pillow` / `PIL`：图片处理（LOGO、加载 GIF、二维码等）
  - `pystray`：系统托盘图标
  - `win11toast`：Windows 通知
  - `cryptography`：账号信息加密（Fernet）
  - `requests`：网络请求（素材下载、恐怖区域 API）
  - `pywin32`（`win32gui`、`win32process`）：窗口/进程操作
- **打包方式**：PyInstaller（由 `.gitignore` 与代码中的 `sys.frozen`、`sys._MEIPASS` 判断可知）
- **运行平台**：仅 Windows

> 注意：仓库内没有 `requirements.txt`、`pyproject.toml`、`setup.py` 等现代 Python 包管理文件，依赖需要手动安装。

## 项目结构

```
D:/HL/jcy
├── README.md              # 面向玩家的使用说明与版本历史（中文）
├── .gitignore             # 忽略 build/、dist/、*.exe、用户配置等
├── jcy/
│   ├── jcy_controller.py  # 程序入口、UAC 提权、单例检查、主控制器
│   ├── jcy_model.py       # 功能配置结构（FeatureConfig）与配置读写（FeatureStateManager）
│   ├── jcy_view.py        # 主界面、各类 UI 控件、素材管理 UI、D2R 多开器 UI
│   ├── file_operations.py # 所有对 jcy.mpq 的文件操作（修改、替换、备份/恢复）
│   ├── jcy_assets.py      # 可下载素材包元数据（ASSETS）
│   ├── jcy_constants.py   # 常量、枚举、物品 ID、自定义音效、魔法词缀、技能 LOGO 等
│   ├── jcy_element.py     # 环境指引/光柱/箭头的实体模板 JSON
│   ├── jcy_paths.py       # 路径解析：开发模式 vs PyInstaller 打包模式
│   ├── jcy_utils.py       # 小工具函数（MD5、可读字节、结果封装）
│   ├── jcy_config.py      # 全局可变状态容器（运行时被填充）
│   ├── upgrade_dialog.py  # 配置升级/重置进度对话框
│   ├── assets/            # 静态资源：bear.ico、donate_wechat.png、loading.gif、help.png
│   ├── bin/               # handle64.exe（用于多开器杀进程句柄）
│   └── jcy.mpq/           # MOD 数据目录（实质为普通文件夹，非 MPQ 归档）
│       ├── modinfo.json   # MOD 元信息
│       ├── config/        # 扩展配置、映射表、选择方案模板
│       └── data/          # D2R 实际读取的游戏资源覆盖文件
```

## 代码组织与模块职责

### 1. `jcy_controller.py`（入口与总控）

- 启动时检查是否以管理员运行（UAC），否则重新提权启动。
- 使用 Windows 互斥体 `Global\D2R_MOD_JCY_MUTEX` 保证单实例；重复启动时激活已有窗口。
- 校验运行路径：要求 `jcy.mpq` 与可执行文件同目录，且父目录链上存在 `D2R.exe`。
- 实例化 `FeatureConfig`、`FeatureStateManager`、`FileOperations`、`FeatureView`。
- 建立 `FunctionId -> FileOperations 方法` 的映射表 `_handlers`，用于应用设置。
- 处理"全局重置"、"创建 MOD 链接（mklink）"、"应用设置"等流程。

### 2. `jcy_model.py`（配置模型）

- `FeatureConfig`：以硬编码字典定义所有功能页签、控件类型、参数选项、默认值。
  - 控件类型常量：`RADIO`、`CHECK`、`SWITCH`、`SPIN`、`TEXT`、`ARRAY`、`SELECT`、`SEPARATOR`、`LOCATION`。
- `FeatureStateManager`：负责 `settings.json` 的读取与保存；损坏时回退到默认状态。

### 3. `jcy_view.py`（视图层）

- `FeatureView`：主窗口，包含底部按钮、Notebook 页签。
- 通用控件：`LabeledRadioGroup`、`LabeledCheckGroup`、`LabeledSpinBox`、`LabeledEntry`、`LabeledIntArray`、`LabeledSelect`、`LabeledCoordinate`。
- `ItemNotificationTable`：道具提醒表格（符文、戒指、项链、护身符等）。
- `MagicAffixUnifiedTable`：蓝装染色配置。
- `AssetManagerUI`：素材管理界面（下载、应用、移除、预览）。
- `D2RLauncherApp`：D2R 多开器界面。
- 支持最小化到系统托盘，关闭时进入托盘。

### 4. `file_operations.py`（核心文件操作）

所有对 `jcy.mpq` 的修改集中于此，主要方法包括：

- 素材包应用/移除：`apply_asset`、`remove_asset`、`scan_asset_package`。
- 通用文件修改：`common_modify_excel`（CSV/TXT）、`common_modify_json`、`common_rename`、备份恢复。
- 各功能处理器：`modify_zhCN_language`、`select_game_setting`、`select_controls_setting`、`modify_mini_cube`、`select_town_portal`、`select_equipment_setting`、`modify_item_rune`、`modify_item_notification`、`modify_magic_affixs` 等。

返回值通常为 `(成功数, 总数)` 或 `(成功数, 总数, 附加信息)`。

### 5. `jcy_assets.py`（素材包元数据）

- `ASSET_CATEGORIES`、`ASSET_TYPE`：素材分类。
- `ASSETS`：每个可下载素材包的详细信息，包括 `id`、`name`、`type`、`url`、`file`、`size`、`md5`、`list`（文件清单）、`apply_method`、`remove_method` 等。
- 素材包从 Gitee 下载，按 `.zip` 文件缓存。

### 6. `jcy_constants.py`（常量）

- 程序信息：名称、版本、发布日期、窗口大小、互斥体名、自定义窗口消息。
- 功能 ID 枚举 `Function`、语言枚举 `Language`、操作枚举 `Operation`、方法枚举 `Methods`。
- 物品 ID 列表 `ITEM_BASE`、杂项映射 `ITEM_MISC`。
- 自定义音效映射 `CUSTOM_SOUNDS`。
- 魔法词缀映射 `MAGIC_AFFIXS` 与染色 `MAGIC_AFFIXS_COLOR`。
- 技能 LOGO 数据 `SKILL_LOGO`。
- 恐怖区域 API 地址 `TERROR_ZONE_API`。

### 7. `jcy_element.py`（实体模板）

大量 JSON 结构模板，用于在地图中添加光柱、箭头、圆环等指引元素，例如：

- `PF_BEACON_WAYPOINT`、`PF_BEACON_QUEST`、`PF_BEACON_UPSTAIRS`、`PF_BEACON_DOWNSTAIRS`
- `ROOMTILES_ARROW_LIGHT1`、`ROOMTILES_ARROW_LIGHT2`
- `WAYPOINT_ARROW_LIGHT1`、`WAYPOINT_ARROW_LIGHT2`
- `ENTITY_DROP_LIGHT`

### 8. `jcy_paths.py`（路径与配置）

- 区分**开发模式**与**打包模式**：
  - 开发模式：配置与资源使用项目目录下的 `jcy/assets/`。
  - 打包模式：配置写入 `%LOCALAPPDATA%/D2R_Mod_jcy/`；资源通过 `sys._MEIPASS` 访问。
- 关键路径：`USER_SETTINGS_PATH`、`DEFAULT_SETTINGS_PATH`、`ASSETS_PATH`、`MOD_PATH`、`HANDLE64_PATH` 等。
- 提供配置合并函数 `merge_configs`。

## 构建与运行

### 开发运行

```bash
cd jcy
python jcy_controller.py
```

要求：

- 当前环境已安装所需依赖。
- 当前目录或其父级路径上存在 `D2R.exe`（`check_d2r_exists` 会检查）。
- 管理员权限：非管理员启动时，程序会尝试重新以管理员身份运行自身。

### 打包

仓库中没有提交 PyInstaller 的 `.spec` 文件或打包脚本，但根据 `.gitignore` 中的条目：

```
build/
dist/
jcy 控制器.spec
package.bat
deploy.bat
startup.bat
jcy 控制器.exe
```

可知本地打包流程大致为：

1. 使用 PyInstaller 将 `jcy_controller.py` 打包为单文件可执行程序。
2. 将生成的 `jcy 控制器.exe` 与 `jcy.mpq` 一起放置到 `Diablo II Resurrected/Mods/jcy/` 目录下。

### 测试

- 仓库内**没有单元测试、集成测试或测试框架配置**。
- 验证方式通常为：启动程序、切换选项、点击"应用设置"，检查 `jcy.mpq` 内文件是否按预期变化，并在 D2R 游戏中验证效果。

## 配置与持久化

### 用户配置

打包运行时，用户配置存储在：

```
%LOCALAPPDATA%\D2R_Mod_jcy\
```

包含：

- `settings.json`：用户功能开关与参数。
- `assets.json`：已应用素材包映射 `<AssetType, AssetId>`。
- `accounts.json`：多开器账号信息（Fernet 加密存储）。
- `.version`：当前控制器版本，用于触发配置升级。
- `terror_zone.json`：恐怖区域缓存。
- `win.json`：窗口几何位置。
- `.machine.key`：多开器加密密钥。

### MOD 数据

- `jcy.mpq/` 是 MOD 的实质数据目录。
- 控制器通过读取/修改该目录下的 JSON、CSV/TXT、sprite、texture 等文件来生效配置。
- 部分功能采用"选择模板"机制：`config/select/` 下存放不同选项的模板文件，应用时复制到目标路径。

### 配置升级

- 启动时若 `.version` 中的版本与 `APP_VERSION` 不一致，会触发 `_upgrade_config`。
- 升级流程：合并默认配置与用户配置 -> 同步所有功能到 MOD 文件 -> 重新应用已下载的素材包。

## 开发约定

- **注释与 UI 文本**：中文为主，部分枚举、键名、文件路径使用英文。
- **功能 ID**：所有功能以 `Function` 枚举的 `value` 作为唯一标识，贯穿配置、UI、处理器映射。
- **控件类型**：
  - `RADIO`：单选组
  - `CHECK`：多选组
  - `SWITCH`：扁平开关行
  - `SPIN`：数值选择器
  - `TEXT`：文本输入
  - `ARRAY`：整数数组输入
  - `SELECT`：下拉选择
  - `LOCATION`：X/Y 坐标输入
- **返回值约定**：文件操作方法通常返回 `(success_count, total_count)` 元组；素材包方法返回 `{"ok": bool, "message": str}`。
- **路径处理**：统一通过 `jcy_paths.py` 中的函数获取路径，避免硬编码。
- **异常处理**：大量方法使用 `try/except` 捕获异常并打印到控制台，避免单个文件错误导致整个设置流程崩溃。

## 安全与风险注意事项

1. **管理员权限**：程序启动时请求 UAC 提权，部分文件操作和进程句柄管理需要管理员权限。
2. **游戏文件修改**：本程序直接修改 D2R 的 MOD 资源文件。虽然以 `-mod` 参数加载属于官方支持的 MOD 方式，但仍存在账号风险，README 与免责声明中已明确说明"使用后导致账号被 Ban 概不负责"。
3. **账号加密**：多开器中的账号密码使用 `cryptography.fernet` 加密，密钥基于机器特征生成（`.machine.key`），仅当前机器可解密。
4. **网络下载**：素材管理器从 Gitee 下载 `.zip` 文件，应用前会校验文件大小与 MD5。
5. **进程句柄**：多开器使用 `bin/handle64.exe`（Sysinternals 工具）关闭 D2R 进程互斥体以实现多开，属于敏感系统操作。
6. **单实例互斥**：程序创建全局互斥体 `Global\D2R_MOD_JCY_MUTEX`，重复启动会激活已有窗口。

## 常见问题定位

- **启动报错"请确认 MOD 包路径"**：检查 `jcy.mpq` 是否与入口脚本/可执行文件同目录，且向上两层能否找到 `D2R.exe`。
- **应用设置后游戏未生效**：D2R 需要重启才能重新加载 MOD 文件。
- **配置升级卡住**：升级会遍历所有功能并重新应用素材包，耗时较长，等待完成即可。
- **素材下载失败**：素材包托管在 Gitee，需要网络可达；下载后务必点击"应用"才会写入 MOD。

## 对外链接

- 玩家论坛/说明文档：`https://bbs.d.163.com/forum.php?mod=viewthread&tid=175119207`
- 源码仓库：`https://github.com/jcymeow/jcy`
- 素材包仓库：Gitee `jcymeow/jcymod_d2r_assets`

# GraphEmailCleaner

[English](#english) | [中文](#chinese)

---

<a name="english"></a>
## 🇬🇧 English

### Introduction
**GraphEmailCleaner** is a powerful, user-friendly GUI tool designed for Microsoft 365 / Exchange Online administrators. It allows for batch deletion of emails across multiple mailboxes using the Microsoft Graph API. 

Unlike traditional PowerShell scripts (`Search-Mailbox`), this tool uses modern Graph API authentication (App + Certificate) and provides a visual interface for managing cleanup tasks safely and efficiently.

### Key Features
*   **GUI Interface**: Easy-to-use Tkinter-based interface. No complex command-line arguments needed.
*   **Automated Setup**: One-click setup to register Azure AD Application, create Service Principal, and generate/upload a Self-signed Certificate automatically.
*   **Batch Processing**: Process multiple mailboxes via a CSV user list.
*   **Advanced Filtering**: Delete emails based on:
    *   Message ID
    *   Subject (contains)
    *   Sender
    *   Date Range
    *   Body Content (keyword search)
    *   Item Class (e.g., IPM.Note, Meeting Request)
*   **Safety First**: Includes a **"Report Only"** mode to preview potential deletions without affecting data.
*   **Detailed Reporting**: Generates CSV reports for every execution, logging success/failure for each item.
*   **Multi-Cloud Support**: Supports both **Global (International)** and **21Vianet (China)** Azure environments.
*   **Clean Uninstallation**: Built-in function to delete the Azure AD App and clean up configurations.

### Prerequisites
*   **OS**: Windows 10/11 or Windows Server (Required for PowerShell & Certificate Store integration).
*   **Permissions**: You must be a **Global Administrator** or have sufficient privileges to register Azure AD Applications and grant `Mail.ReadWrite` permissions.
*   **Runtime**: No Python installation required if using the compiled `.exe`.

### Installation & Usage

#### Option 1: Run the Executable (Recommended)
1.  Download the latest `GraphEmailCleaner.exe` from the [Releases](../../releases) page.
2.  Run the executable as Administrator (recommended for Certificate operations).

#### Option 2: Run from Source
1.  Clone the repository:
    ```bash
    git clone https://github.com/andylu1988/GraphEmailCleaner.git
    cd GraphEmailCleaner
    ```
2.  Install dependencies:
    ```bash
    pip install requests azure-identity tkcalendar
    ```
3.  Run the script:
    ```bash
    python graph_email_cleaner.py
    ```

### How to Use

#### Step 1: Initialization (Setup Tab)
1.  Open the tool and go to the **"1. Setup"** tab.
2.  Select your cloud environment (**Global** or **21Vianet**).
3.  Click **"Start Setup"**.
4.  A browser window will open for Azure authentication. Log in with your Admin account.
5.  The tool will automatically:
    *   Create an Azure AD App.
    *   Generate a local Self-signed Certificate.
    *   Upload the certificate to Azure.
    *   Grant `Mail.ReadWrite` and `User.Read.All` permissions.
6.  Once finished, the App ID and Certificate Thumbprint will be saved automatically.

#### Step 2: Cleanup (Cleanup Tab)
1.  Switch to the **"2. Cleanup"** tab.
2.  **Target Users**: Click "Browse..." to select a CSV file containing the target users.
    *   **CSV Format**: Must have a header named `UserPrincipalName`.
    *   Example:
        ```csv
        UserPrincipalName
        user1@example.com
        user2@example.com
        ```
3.  **Filters**: Enter criteria to identify emails to delete (e.g., Subject, Sender, Date Range).
    *   *Note: Leave fields empty to ignore them.*
4.  **Action**:
    *   Check **"Report Only"** to simulate the run.
    *   Uncheck it to actually **DELETE** emails.
5.  Click **"Start"**.
6.  Check the generated CSV report in the `Documents/GraphEmailCleaner/Reports` folder.

### Development
To build the executable yourself:
1.  Install PyInstaller: `pip install pyinstaller`
2.  Run the build script:
    ```bash
    python build_release.py
    ```
3.  Enter the version number when prompted. The output will be in the `dist/` folder.

---

<a name="chinese"></a>
## 🇨🇳 中文 (Chinese)

### 简介
**GraphEmailCleaner** 是一款专为 Microsoft 365 / Exchange Online 管理员设计的图形化邮件清理工具。它利用 Microsoft Graph API 实现了跨邮箱的批量邮件删除功能。

相比传统的 PowerShell 脚本 (`Search-Mailbox`)，本工具采用了现代化的 Graph API 认证方式（App + 证书），并提供了直观的界面，让邮件清理任务更加安全、高效。

### 主要功能
*   **图形化界面**: 基于 Tkinter 开发，操作简单，无需记忆复杂的命令行参数。
*   **自动化配置**: 一键完成 Azure AD 应用程序注册、服务主体创建以及自签名证书的生成与上传。
*   **批量处理**: 支持通过 CSV 文件导入用户列表，批量扫描多个邮箱。
*   **高级过滤**: 支持多种删除条件：
    *   Message ID (邮件 ID)
    *   Subject (标题包含)
    *   Sender (发件人)
    *   Date Range (日期范围)
    *   Body Content (正文关键字搜索)
    *   Item Class (邮件类型，如会议邀请等)
*   **安全模式**: 提供 **"仅报告 (Report Only)"** 模式，可预演删除过程，确保不误删数据。
*   **详细报告**: 每次运行都会生成 CSV 报告，记录每一封邮件的处理状态（成功/失败/跳过）。
*   **多环境支持**: 支持 **Global (国际版)** 和 **21Vianet (世纪互联)** Azure 环境。
*   **一键卸载**: 内置 "删除应用" 功能，可快速清理 Azure AD 中的应用配置。

### 前置条件
*   **操作系统**: Windows 10/11 或 Windows Server (需要调用 PowerShell 和证书存储)。
*   **权限**: 需要 **全局管理员 (Global Admin)** 权限以注册应用并授予 `Mail.ReadWrite` 权限。
*   **运行环境**: 如果使用编译好的 `.exe` 文件，则无需安装 Python。

### 安装与使用

#### 方法 1: 直接运行 (推荐)
1.  在 [Releases](../../releases) 页面下载最新的 `GraphEmailCleaner.exe`。
2.  建议以管理员身份运行（以便顺利操作本地证书存储）。

#### 方法 2: 源码运行
1.  克隆仓库:
    ```bash
    git clone https://github.com/andylu1988/GraphEmailCleaner.git
    cd GraphEmailCleaner
    ```
2.  安装依赖:
    ```bash
    pip install requests azure-identity tkcalendar
    ```
3.  运行脚本:
    ```bash
    python graph_email_cleaner.py
    ```

### 使用指南

#### 第一步：初始化 (Setup Tab)
1.  打开工具，进入 **"1. 初始化配置 (Setup)"** 标签页。
2.  选择云环境 (**Global** 或 **21Vianet**)。
3.  点击 **"开始初始化 (Start Setup)"**。
4.  浏览器将弹出 Azure 登录界面，请使用管理员账号登录。
5.  工具将自动执行以下操作：
    *   创建 Azure AD 应用程序。
    *   生成本地自签名证书。
    *   将证书公钥上传至 Azure。
    *   授予 `Mail.ReadWrite` 和 `User.Read.All` 权限。
6.  完成后，App ID 和证书指纹会自动保存。

#### 第二步：邮件清理 (Cleanup Tab)
1.  切换到 **"2. 邮件清理 (Cleanup)"** 标签页。
2.  **目标用户**: 点击 "浏览..." 选择包含目标用户的 CSV 文件。
    *   **CSV 格式**: 必须包含表头 `UserPrincipalName`。
    *   示例:
        ```csv
        UserPrincipalName
        zhangsan@example.com
        lisi@example.com
        ```
3.  **过滤条件**: 输入筛选条件（如标题、发件人、时间范围等）。
    *   *注：留空则表示忽略该条件。*
4.  **操作选项**:
    *   勾选 **"仅生成报告"**：仅模拟运行，不执行删除。
    *   取消勾选：**真实删除** 邮件（不可恢复）。
5.  点击 **"开始执行 (Start)"**。
6.  运行结束后，可在 `文档/GraphEmailCleaner/Reports` 目录下查看 CSV 报告。

### 开发构建
如果你想自己打包 EXE 文件：
1.  安装 PyInstaller: `pip install pyinstaller`
2.  运行构建脚本:
    ```bash
    python build_release.py
    ```
3.  根据提示输入版本号，构建好的文件将位于 `dist/` 目录。

---

### Disclaimer / 免责声明
This tool deletes data permanently. The author is not responsible for any data loss caused by misuse or bugs. Please always use "Report Only" mode first to verify your filters.

本工具会永久删除数据。作者不对因误操作或软件缺陷导致的数据丢失负责。请务必先使用 "仅报告" 模式验证过滤条件。

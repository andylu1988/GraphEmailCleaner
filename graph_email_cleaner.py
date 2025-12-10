import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
import subprocess
import json
import os
import sys
import threading
import requests
import time
import csv
from datetime import datetime, timedelta

# 检查依赖库
try:
    from azure.identity import InteractiveBrowserCredential
except ImportError:
    # 依赖将在打包或运行时处理，这里仅做检查
    pass

class GraphEmailCleanerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Graph API 邮件清理工具 (Graph Email Cleaner)")
        self.root.geometry("950x800")
        
        # 设置样式
        style = ttk.Style()
        style.theme_use('clam')
        
        # 变量存储
        self.documents_dir = os.path.join(os.path.expanduser("~"), "Documents", "GraphEmailCleaner")
        if not os.path.exists(self.documents_dir):
            os.makedirs(self.documents_dir)
            
        self.log_file_path = os.path.join(self.documents_dir, "app.log")
        self.config_file_path = os.path.join(self.documents_dir, "config.json")
        self.reports_dir = os.path.join(self.documents_dir, "Reports")
        if not os.path.exists(self.reports_dir):
            os.makedirs(self.reports_dir)
        
        self.app_id_var = tk.StringVar()
        self.tenant_id_var = tk.StringVar()
        self.thumbprint_var = tk.StringVar()
        self.csv_path_var = tk.StringVar()
        self.report_only_var = tk.BooleanVar(value=True) # 默认开启报告模式，防止误删
        self.env_var = tk.StringVar(value="Global") # Moved here for config loading

        # 搜索条件变量
        self.criteria_msg_id = tk.StringVar()
        self.criteria_subject = tk.StringVar()
        self.criteria_sender = tk.StringVar()
        self.criteria_recipient = tk.StringVar()
        self.criteria_body = tk.StringVar()
        self.criteria_start_date = tk.StringVar()
        self.criteria_end_date = tk.StringVar()
        self.criteria_item_class = tk.StringVar(value="IPM.Note")

        # 主框架
        main_frame = ttk.Frame(root)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # 选项卡
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill="both", expand=True)

        # Tab 1: 初始化配置
        self.tab_setup = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_setup, text="1. 初始化配置 (Setup)")
        self.build_setup_tab()

        # Tab 2: 邮件清理
        self.tab_cleanup = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_cleanup, text="2. 邮件清理 (Cleanup)")
        self.build_cleanup_tab()

        # 日志区域 (底部共享)
        log_frame = ttk.LabelFrame(main_frame, text="执行日志")
        log_frame.pack(fill="both", expand=True, pady=(10, 0))
        
        self.log_area = scrolledtext.ScrolledText(log_frame, height=10, state='disabled', font=("Consolas", 9))
        self.log_area.pack(fill="both", expand=True, padx=5, pady=5)
        
        # 日志链接
        link_lbl = tk.Label(log_frame, text=f"日志文件: {self.log_file_path}", fg="blue", cursor="hand2")
        link_lbl.pack(anchor="w", padx=5)
        link_lbl.bind("<Button-1>", lambda e: os.startfile(self.log_file_path) if os.path.exists(self.log_file_path) else None)

        # 报告链接
        self.report_link_lbl = tk.Label(log_frame, text="", fg="blue", cursor="hand2")
        self.report_link_lbl.pack(anchor="w", padx=5)

        # 加载配置
        self.load_config()

    def update_report_link(self, path):
        def _update():
            self.report_link_lbl.config(text=f"最新报告: {path}")
            self.report_link_lbl.bind("<Button-1>", lambda e: os.startfile(path) if os.path.exists(path) else None)
        self.root.after(0, _update)

    def load_config(self):
        if os.path.exists(self.config_file_path):
            try:
                with open(self.config_file_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    self.app_id_var.set(config.get('app_id', ''))
                    self.tenant_id_var.set(config.get('tenant_id', ''))
                    self.thumbprint_var.set(config.get('thumbprint', ''))
                    self.csv_path_var.set(config.get('csv_path', ''))
                    self.env_var.set(config.get('env', 'Global'))
                    self.log(">>> 已加载上次保存的配置")
            except Exception as e:
                self.log(f"X 加载配置失败: {e}")

    def save_config(self):
        config = {
            'app_id': self.app_id_var.get(),
            'tenant_id': self.tenant_id_var.get(),
            'thumbprint': self.thumbprint_var.get(),
            'csv_path': self.csv_path_var.get(),
            'env': self.env_var.get()
        }
        try:
            with open(self.config_file_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=4)
            self.log(">>> 配置已保存")
        except Exception as e:
            self.log(f"X 保存配置失败: {e}")

    def log(self, message):
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        full_msg = f"[{timestamp}] {message}"
        
        self.log_area.config(state='normal')
        self.log_area.insert(tk.END, full_msg + "\n")
        self.log_area.see(tk.END)
        self.log_area.config(state='disabled')
        
        try:
            with open(self.log_file_path, "a", encoding="utf-8") as f:
                f.write(full_msg + "\n")
        except:
            pass

    # ================= Tab 1: Setup Logic =================
    def build_setup_tab(self):
        frame = ttk.Frame(self.tab_setup, padding=20)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="环境初始化", font=("Microsoft YaHei UI", 16, "bold")).pack(anchor="w", pady=10)
        ttk.Label(frame, text="此步骤将登录 Azure AD，创建 App，配置证书，并授予 Mail.ReadWrite (读写所有邮件) 权限。", wraplength=800).pack(anchor="w", pady=5)

        # 环境选择
        env_frame = ttk.Frame(frame)
        env_frame.pack(anchor="w", pady=10)
        ttk.Label(env_frame, text="云环境: ").pack(side="left")
        # self.env_var is already initialized in __init__
        ttk.Radiobutton(env_frame, text="Global (国际版)", variable=self.env_var, value="Global").pack(side="left", padx=10)
        ttk.Radiobutton(env_frame, text="21Vianet (世纪互联)", variable=self.env_var, value="China").pack(side="left", padx=10)

        self.btn_setup = ttk.Button(frame, text="开始初始化 (Start Setup)", command=self.start_setup_thread)
        self.btn_setup.pack(pady=10, ipadx=20, ipady=5)

        self.btn_delete = ttk.Button(frame, text="删除应用 (Delete App)", command=self.start_delete_thread)
        self.btn_delete.pack(pady=5, ipadx=20, ipady=5)

    def start_delete_thread(self):
        if not self.app_id_var.get():
            messagebox.showerror("错误", "未找到 App ID，无法执行删除。")
            return
        
        if messagebox.askyesno("确认删除", f"确定要删除 Azure AD 应用 ({self.app_id_var.get()}) 吗？\n这将清除云端配置，且不可恢复！"):
            self.btn_delete.config(state="disabled")
            threading.Thread(target=self.run_delete_app, daemon=True).start()

    def start_setup_thread(self):
        self.btn_setup.config(state="disabled")
        threading.Thread(target=self.run_setup, daemon=True).start()

    def run_powershell_script(self, script):
        # Wrap script in try/catch to ensure errors are propagated as exit codes
        wrapped_script = f"""
        $ErrorActionPreference = 'Stop'
        try {{
            {script}
        }} catch {{
            Write-Error $_
            exit 1
        }}
        """
        command = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", wrapped_script]
        # creationflags=0x08000000 (CREATE_NO_WINDOW) to hide console window if packaged
        creation_flags = 0x08000000 if sys.platform == 'win32' else 0
        process = subprocess.run(command, capture_output=True, text=True, creationflags=creation_flags)
        if process.returncode != 0:
            raise Exception(f"PowerShell Error: {process.stderr}")
        return process.stdout.strip()

    def run_setup(self):
        try:
            env = self.env_var.get()
            if env == "China":
                authority_host = "https://login.chinacloudapi.cn"
                graph_endpoint = "https://microsoftgraph.chinacloudapi.cn"
                scope = "https://microsoftgraph.chinacloudapi.cn/.default"
            else:
                authority_host = "https://login.microsoftonline.com"
                graph_endpoint = "https://graph.microsoft.com"
                scope = "https://graph.microsoft.com/.default"

            self.log(f">>> 正在启动 Azure 登录 ({env})...")
            # Lazy import to avoid issues if not installed when GUI starts (though we check at top)
            from azure.identity import InteractiveBrowserCredential
            credential = InteractiveBrowserCredential(authority=authority_host)
            token = credential.get_token(scope)
            headers = {"Authorization": f"Bearer {token.token}", "Content-Type": "application/json"}
            
            # 获取租户信息
            resp = requests.get(f"{graph_endpoint}/v1.0/organization", headers=headers)
            if resp.status_code != 200: raise Exception(f"获取租户失败: {resp.text}")
            org_info = resp.json()['value'][0]
            tenant_id = org_info['id']
            self.tenant_id_var.set(tenant_id)
            self.log(f"√ 租户 ID: {tenant_id}")

            # 本地生成证书
            self.log(">>> 生成自签名证书...")
            ps_script = """
            $cert = New-SelfSignedCertificate -DnsName "GraphEmailCleaner-Cert" -CertStoreLocation "cert:\\CurrentUser\\My" -KeyExportPolicy Exportable -Provider "Microsoft Enhanced RSA and AES Cryptographic Provider" -NotAfter (Get-Date).AddYears(2)
            $thumbprint = $cert.Thumbprint
            $certContent = [System.Convert]::ToBase64String($cert.GetRawCertData())
            $result = @{Thumbprint=$thumbprint; Base64=$certContent}
            $result | ConvertTo-Json -Compress
            """
            cert_json = self.run_powershell_script(ps_script)
            cert_data = json.loads(cert_json)
            thumbprint = cert_data['Thumbprint']
            cert_blob = cert_data['Base64']
            self.thumbprint_var.set(thumbprint)
            self.log(f"√ 证书生成成功: {thumbprint}")

            # 创建 App
            self.log(">>> 创建 Azure AD 应用程序...")
            app_body = {
                "displayName": "GraphEmailCleaner-App",
                "signInAudience": "AzureADMyOrg",
                "keyCredentials": [{"type": "AsymmetricX509Cert", "usage": "Verify", "key": cert_blob, "displayName": "Auto-Cert"}]
            }
            resp = requests.post(f"{graph_endpoint}/v1.0/applications", headers=headers, json=app_body)
            if resp.status_code != 201: raise Exception(f"创建 App 失败: {resp.text}")
            app_id = resp.json()['appId']
            self.app_id_var.set(app_id)
            self.log(f"√ App 创建成功: {app_id}")

            # 创建 SP
            time.sleep(5)
            sp_body = {"appId": app_id}
            resp = requests.post(f"{graph_endpoint}/v1.0/servicePrincipals", headers=headers, json=sp_body)
            if resp.status_code == 201:
                sp_id = resp.json()['id']
            else:
                # 尝试获取
                resp = requests.get(f"{graph_endpoint}/v1.0/servicePrincipals?$filter=appId eq '{app_id}'", headers=headers)
                sp_id = resp.json()['value'][0]['id']
            self.log(f"√ 服务主体就绪: {sp_id}")

            # 授予权限 Mail.ReadWrite, User.Read.All
            self.log(">>> 正在授予 API 权限...")
            # 1. 找到 Microsoft Graph 的 SP
            # Graph AppId is consistent: 00000003-0000-0000-c000-000000000000
            resp = requests.get(f"{graph_endpoint}/v1.0/servicePrincipals?$filter=appId eq '00000003-0000-0000-c000-000000000000'", headers=headers)
            graph_sp = resp.json()['value'][0]
            graph_sp_id = graph_sp['id']

            roles_to_add = ["Mail.ReadWrite", "User.Read.All"]
            for role_name in roles_to_add:
                role_id = next((r['id'] for r in graph_sp['appRoles'] if r['value'] == role_name), None)
                if role_id:
                    assign_body = {"principalId": sp_id, "resourceId": graph_sp_id, "appRoleId": role_id}
                    r = requests.post(f"{graph_endpoint}/v1.0/servicePrincipals/{sp_id}/appRoleAssignments", headers=headers, json=assign_body)
                    if r.status_code in [201, 409]:
                        self.log(f"√ 权限 {role_name} 授予成功")
                    else:
                        self.log(f"X 权限 {role_name} 授予失败: {r.text}")
            
            self.log(">>> 初始化完成！请切换到 '邮件清理' 标签页进行操作。")
            self.save_config()
            messagebox.showinfo("成功", "初始化完成！\nApp ID 和 证书指纹 已自动填入清理页面。")

        except Exception as e:
            self.log(f"X 错误: {e}")
            messagebox.showerror("错误", str(e))
        finally:
            self.btn_setup.config(state="normal")

    def run_delete_app(self):
        try:
            app_id = self.app_id_var.get()
            env = self.env_var.get()
            
            if env == "China":
                authority_host = "https://login.chinacloudapi.cn"
                graph_endpoint = "https://microsoftgraph.chinacloudapi.cn"
                scope = "https://microsoftgraph.chinacloudapi.cn/.default"
            else:
                authority_host = "https://login.microsoftonline.com"
                graph_endpoint = "https://graph.microsoft.com"
                scope = "https://graph.microsoft.com/.default"

            self.log(f">>> 正在启动 Azure 登录以删除应用 ({env})...")
            from azure.identity import InteractiveBrowserCredential
            credential = InteractiveBrowserCredential(authority=authority_host)
            token = credential.get_token(scope)
            headers = {"Authorization": f"Bearer {token.token}", "Content-Type": "application/json"}

            # 1. Delete Service Principal
            self.log(f">>> 查找服务主体 (SP)...")
            resp = requests.get(f"{graph_endpoint}/v1.0/servicePrincipals?$filter=appId eq '{app_id}'", headers=headers)
            if resp.status_code == 200 and resp.json().get('value'):
                sp_id = resp.json()['value'][0]['id']
                self.log(f"  删除 SP: {sp_id}")
                requests.delete(f"{graph_endpoint}/v1.0/servicePrincipals/{sp_id}", headers=headers)
            else:
                self.log("  未找到 SP，跳过")

            # 2. Delete Application
            self.log(f">>> 查找应用程序 (App)...")
            resp = requests.get(f"{graph_endpoint}/v1.0/applications?$filter=appId eq '{app_id}'", headers=headers)
            if resp.status_code == 200 and resp.json().get('value'):
                obj_id = resp.json()['value'][0]['id']
                self.log(f"  删除 App: {obj_id}")
                requests.delete(f"{graph_endpoint}/v1.0/applications/{obj_id}", headers=headers)
                self.log("√ 应用删除成功")
            else:
                self.log("  未找到 App，可能已被删除")

            # 3. Clear Config
            self.app_id_var.set("")
            self.tenant_id_var.set("")
            self.thumbprint_var.set("")
            self.save_config()
            
            messagebox.showinfo("成功", "应用已删除，配置已清除。")

        except Exception as e:
            self.log(f"X 删除失败: {e}")
            messagebox.showerror("错误", str(e))
        finally:
            self.btn_delete.config(state="normal")

    # ================= Tab 2: Cleanup Logic =================
    def build_cleanup_tab(self):
        frame = ttk.Frame(self.tab_cleanup, padding=10)
        frame.pack(fill="both", expand=True)

        # 1. 认证信息
        info_frame = ttk.LabelFrame(frame, text="认证信息 (自动填入)")
        info_frame.pack(fill="x", pady=5)
        
        grid_opts = {'padx': 5, 'pady': 2, 'sticky': 'w'}
        ttk.Label(info_frame, text="App ID:").grid(row=0, column=0, **grid_opts)
        ttk.Entry(info_frame, textvariable=self.app_id_var, width=40).grid(row=0, column=1, **grid_opts)
        
        ttk.Label(info_frame, text="Tenant ID:").grid(row=0, column=2, **grid_opts)
        ttk.Entry(info_frame, textvariable=self.tenant_id_var, width=40).grid(row=0, column=3, **grid_opts)
        
        ttk.Label(info_frame, text="Cert Thumbprint:").grid(row=1, column=0, **grid_opts)
        ttk.Entry(info_frame, textvariable=self.thumbprint_var, width=40).grid(row=1, column=1, **grid_opts)

        # 2. 目标用户
        target_frame = ttk.LabelFrame(frame, text="目标用户")
        target_frame.pack(fill="x", pady=5)
        
        ttk.Label(target_frame, text="用户列表 CSV:").pack(side="left", padx=5)
        ttk.Entry(target_frame, textvariable=self.csv_path_var, width=60).pack(side="left", padx=5)
        ttk.Button(target_frame, text="浏览...", command=self.browse_csv).pack(side="left", padx=5)
        ttk.Label(target_frame, text="(CSV 需包含 'UserPrincipalName' 列)").pack(side="left", padx=5)

        # 3. 过滤条件
        filter_frame = ttk.LabelFrame(frame, text="删除条件 (留空则忽略)")
        filter_frame.pack(fill="x", pady=5)
        
        # Row 1
        ttk.Label(filter_frame, text="Message ID (需包含 <>):").grid(row=0, column=0, **grid_opts)
        ttk.Entry(filter_frame, textvariable=self.criteria_msg_id, width=30).grid(row=0, column=1, **grid_opts)
        
        ttk.Label(filter_frame, text="Item Class:").grid(row=0, column=2, **grid_opts)
        self.cb_item_class = ttk.Combobox(filter_frame, textvariable=self.criteria_item_class, width=28)
        self.cb_item_class['values'] = ('IPM.Note', 'IPM.Schedule.Meeting.Request', 'IPM.Schedule.Meeting.Canceled', 'IPM.Appointment')
        self.cb_item_class.grid(row=0, column=3, **grid_opts)

        # Row 2
        ttk.Label(filter_frame, text="标题包含 (Subject):").grid(row=1, column=0, **grid_opts)
        ttk.Entry(filter_frame, textvariable=self.criteria_subject, width=30).grid(row=1, column=1, **grid_opts)
        
        ttk.Label(filter_frame, text="发件人 (Sender):").grid(row=1, column=2, **grid_opts)
        ttk.Entry(filter_frame, textvariable=self.criteria_sender, width=30).grid(row=1, column=3, **grid_opts)

        # Row 3
        ttk.Label(filter_frame, text="开始时间 (YYYY-MM-DD):").grid(row=2, column=0, **grid_opts)
        ttk.Entry(filter_frame, textvariable=self.criteria_start_date, width=30).grid(row=2, column=1, **grid_opts)
        
        ttk.Label(filter_frame, text="结束时间 (YYYY-MM-DD):").grid(row=2, column=2, **grid_opts)
        ttk.Entry(filter_frame, textvariable=self.criteria_end_date, width=30).grid(row=2, column=3, **grid_opts)

        # Row 4
        ttk.Label(filter_frame, text="正文包含 (Body):").grid(row=3, column=0, **grid_opts)
        ttk.Entry(filter_frame, textvariable=self.criteria_body, width=80).grid(row=3, column=1, columnspan=3, **grid_opts)

        # 4. 操作选项
        action_frame = ttk.LabelFrame(frame, text="操作选项")
        action_frame.pack(fill="x", pady=5)
        
        ttk.Checkbutton(action_frame, text="仅生成报告 (不执行删除) - 推荐先运行此模式", variable=self.report_only_var).pack(side="left", padx=10, pady=5)
        ttk.Label(action_frame, text="注意：无论是否勾选，程序都会在 CSV 目录生成一份包含详细信息的报告文件。").pack(side="left", padx=10)

        # 5. 操作按钮
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(pady=10)
        self.btn_cleanup = ttk.Button(btn_frame, text="开始执行 (Start)", command=self.start_cleanup_thread)
        self.btn_cleanup.pack(ipadx=20, ipady=5)

    def browse_csv(self):
        path = filedialog.askopenfilename(filetypes=[("CSV Files", "*.csv")])
        if path: self.csv_path_var.set(path)

    def start_cleanup_thread(self):
        if not self.app_id_var.get() or not self.thumbprint_var.get() or not self.tenant_id_var.get():
            messagebox.showerror("错误", "请先完成初始化配置或手动填入 AppID/TenantID/Thumbprint")
            return
        if not self.csv_path_var.get():
            messagebox.showerror("错误", "请选择用户列表 CSV 文件")
            return
        
        mode_text = "【仅报告模式】" if self.report_only_var.get() else "【删除模式】"
        warn_text = "\n\n注意：删除操作不可逆！" if not self.report_only_var.get() else ""
        
        if messagebox.askyesno("确认", f"即将以 {mode_text} 运行。\n程序将生成 CSV 报告。{warn_text}\n是否继续？"):
            self.save_config()
            self.btn_cleanup.config(state="disabled")
            threading.Thread(target=self.run_cleanup, daemon=True).start()

    def get_token_from_cert(self, tenant_id, client_id, thumbprint, env):
        authority = "https://login.chinacloudapi.cn" if env == "China" else "https://login.microsoftonline.com"
        scope = "https://microsoftgraph.chinacloudapi.cn/.default" if env == "China" else "https://graph.microsoft.com/.default"
        
        # Use raw string and .replace to avoid f-string/PowerShell format collision
        ps_template = r"""
        $ErrorActionPreference = 'Stop'
        try {
            $Thumbprint = "__THUMBPRINT__"
            $TenantId = "__TENANTID__"
            $ClientId = "__CLIENTID__"
            $Scope = "__SCOPE__"
            $Authority = "__AUTHORITY__/$TenantId/oauth2/v2.0/token"

            $Cert = Get-Item "Cert:\CurrentUser\My\$Thumbprint"
            if (-not $Cert) { throw "Certificate with thumbprint $Thumbprint not found in CurrentUser\My" }
            
            function ConvertTo-Base64UrlString([byte[]]$Bytes) {
                [Convert]::ToBase64String($Bytes).Split('=')[0].Replace('+', '-').Replace('/', '_')
            }

            # PowerShell -f operator uses {0}, {1} etc.
            # We need to escape literal curly braces as {{ and }} for PowerShell format string
            $HeaderTemplate = '{{ "alg": "RS256", "x5t": "{0}", "typ": "JWT" }}'
            $HeaderJson = $HeaderTemplate -f [Convert]::ToBase64String($Cert.GetCertHash())
            $Header = [System.Text.Encoding]::UTF8.GetBytes($HeaderJson)
            $HeaderStr = ConvertTo-Base64UrlString $Header

            $Now = [Math]::Floor([decimal](Get-Date).ToUniversalTime().Subtract([datetime]'1970-01-01').TotalSeconds)
            $Exp = $Now + 300
            
            $PayloadTemplate = '{{ "aud": "{0}", "exp": {1}, "iss": "{2}", "jti": "{3}", "nbf": {4}, "sub": "{2}" }}'
            $PayloadJson = $PayloadTemplate -f $Authority, $Exp, $ClientId, [Guid]::NewGuid(), $Now
            $Payload = [System.Text.Encoding]::UTF8.GetBytes($PayloadJson)
            $PayloadStr = ConvertTo-Base64UrlString $Payload

            $ToSign = [System.Text.Encoding]::UTF8.GetBytes("$HeaderStr.$PayloadStr")
            
            $RSACrypto = $Cert.PrivateKey
            if (-not $RSACrypto) { throw "Private key not accessible for certificate" }

            $Signature = $null
            if ($RSACrypto.GetType().Name -match "RSACryptoServiceProvider") {
                # Legacy CSP
                $Signature = $RSACrypto.SignData($ToSign, "SHA256")
            } else {
                # CNG / KSP
                $Signature = $RSACrypto.SignData($ToSign, [System.Security.Cryptography.HashAlgorithmName]::SHA256, [System.Security.Cryptography.RSASignaturePadding]::Pkcs1)
            }

            $SignatureStr = ConvertTo-Base64UrlString $Signature

            $JWT = "$HeaderStr.$PayloadStr.$SignatureStr"

            $Body = @{
                client_id = $ClientId
                scope = $Scope
                client_assertion_type = "urn:ietf:params:oauth:client-assertion-type:jwt-bearer"
                client_assertion = $JWT
                grant_type = "client_credentials"
            }

            $Response = Invoke-RestMethod -Method Post -Uri $Authority -Body $Body
            Write-Output $Response.access_token
        } catch {
            Write-Error $_
            exit 1
        }
        """
        
        script = ps_template.replace("__THUMBPRINT__", thumbprint)\
                            .replace("__TENANTID__", tenant_id)\
                            .replace("__CLIENTID__", client_id)\
                            .replace("__SCOPE__", scope)\
                            .replace("__AUTHORITY__", authority)
                            
        return self.run_powershell_script(script)

    def run_cleanup(self):
        try:
            app_id = self.app_id_var.get()
            tenant_id = self.tenant_id_var.get()
            thumbprint = self.thumbprint_var.get()
            env = self.env_var.get()
            report_only = self.report_only_var.get()
            
            graph_endpoint = "https://microsoftgraph.chinacloudapi.cn" if env == "China" else "https://graph.microsoft.com"

            self.log(">>> 正在获取 Access Token...")
            token = self.get_token_from_cert(tenant_id, app_id, thumbprint, env)
            if not token: raise Exception("无法获取 Token")
            
            headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
            self.log("√ Token 获取成功")

            # 读取 CSV
            users = []
            with open(self.csv_path_var.get(), 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if 'UserPrincipalName' in row:
                        users.append(row['UserPrincipalName'])
            
            self.log(f">>> 读取到 {len(users)} 个目标用户")

            # 准备报告文件
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            report_filename = f"CleanupReport_{timestamp}.csv"
            report_path = os.path.join(self.reports_dir, report_filename)
            
            self.log(f">>> 创建报告文件: {report_path}")
            self.update_report_link(report_path)
            
            with open(report_path, 'w', newline='', encoding='utf-8-sig') as csvfile:
                fieldnames = ['UserPrincipalName', 'MessageId', 'Subject', 'Sender', 'ReceivedDateTime', 'CreatedDateTime', 'Action', 'Status', 'Details']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()

                # 构建 Filter
                filters = []
                if self.criteria_msg_id.get(): filters.append(f"internetMessageId eq '{self.criteria_msg_id.get()}'")
                if self.criteria_subject.get(): filters.append(f"contains(subject, '{self.criteria_subject.get()}')")
                if self.criteria_sender.get(): filters.append(f"from/emailAddress/address eq '{self.criteria_sender.get()}'")
                
                # Date handling: normalize / to -
                start_date = self.criteria_start_date.get().strip().replace('/', '-')
                end_date = self.criteria_end_date.get().strip().replace('/', '-')
                
                if start_date: filters.append(f"receivedDateTime ge {start_date}T00:00:00Z")
                if end_date: filters.append(f"receivedDateTime le {end_date}T23:59:59Z")

                filter_str = " and ".join(filters)
                body_keyword = self.criteria_body.get()

                for user in users:
                    self.log(f"--- 处理用户: {user} ---")
                    try:
                        url = f"{graph_endpoint}/v1.0/users/{user}/messages"
                        params = {"$top": 100, "$select": "id,subject,from,receivedDateTime,createdDateTime,body"}
                        if filter_str: params["$filter"] = filter_str
                        
                        if body_keyword:
                            params["$search"] = f'"body:{body_keyword}"'
                            headers["ConsistencyLevel"] = "eventual"
                        
                        while url:
                            resp = requests.get(url, headers=headers, params=params if url == f"{graph_endpoint}/v1.0/users/{user}/messages" else None)
                            if resp.status_code != 200:
                                self.log(f"  X 查询失败: {resp.text}")
                                writer.writerow({'UserPrincipalName': user, 'Status': 'Error', 'Details': resp.text})
                                break
                            
                            data = resp.json()
                            messages = data.get('value', [])
                            
                            if not messages:
                                self.log("  无匹配邮件")
                                break

                            for msg in messages:
                                should_delete = True
                                if body_keyword and "$search" not in params:
                                    content = msg.get('body', {}).get('content', '')
                                    if body_keyword.lower() not in content.lower():
                                        should_delete = False

                                if should_delete:
                                    msg_id = msg['id']
                                    subject = msg.get('subject', 'No Subject')
                                    received = msg.get('receivedDateTime')
                                    created = msg.get('createdDateTime')
                                    sender = msg.get('from', {}).get('emailAddress', {}).get('address', 'Unknown')
                                    
                                    row_data = {
                                        'UserPrincipalName': user,
                                        'MessageId': msg_id,
                                        'Subject': subject,
                                        'Sender': sender,
                                        'ReceivedDateTime': received,
                                        'CreatedDateTime': created,
                                        'Action': 'ReportOnly' if report_only else 'Delete',
                                        'Status': 'Pending',
                                        'Details': ''
                                    }

                                    if report_only:
                                        self.log(f"  [报告] 发现邮件: {subject}")
                                        row_data['Status'] = 'Skipped'
                                        row_data['Details'] = 'Report Only Mode'
                                    else:
                                        self.log(f"  正在删除: [{received}] {subject}")
                                        del_resp = requests.delete(f"{graph_endpoint}/v1.0/users/{user}/messages/{msg_id}", headers=headers)
                                        if del_resp.status_code == 204:
                                            self.log("    √ 删除成功")
                                            row_data['Status'] = 'Success'
                                        else:
                                            self.log(f"    X 删除失败: {del_resp.status_code}")
                                            row_data['Status'] = 'Failed'
                                            row_data['Details'] = f"Status Code: {del_resp.status_code}"
                                    
                                    writer.writerow(row_data)
                                    csvfile.flush() # 实时写入

                            url = data.get('@odata.nextLink')
                            
                    except Exception as ue:
                        self.log(f"  X 处理用户出错: {ue}")
                        writer.writerow({'UserPrincipalName': user, 'Status': 'Error', 'Details': str(ue)})

            self.log(f">>> 任务完成！报告已保存至: {report_path}")
            messagebox.showinfo("完成", f"任务已完成。\n报告文件: {report_path}")

        except Exception as e:
            self.log(f"X 运行时错误: {e}")
            messagebox.showerror("错误", str(e))
        finally:
            self.btn_cleanup.config(state="normal")

if __name__ == "__main__":
    root = tk.Tk()
    app = GraphEmailCleanerApp(root)
    root.mainloop()
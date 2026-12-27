using System;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Windows.Forms;
using System.Diagnostics;
using System.Reflection;

class InstallForm : Form {
    TextBox pathBox;
    CheckBox chkDesktop, chkAuto, chkRun;

    public InstallForm() {
        Text = "LBEE 进度查看器 · 安装";
        ClientSize = new Size(540, 344);
        FormBorderStyle = FormBorderStyle.FixedDialog;
        StartPosition = FormStartPosition.CenterScreen;
        MaximizeBox = false;
        MinimizeBox = false;
        Font = new Font("Microsoft YaHei UI", 9.5f);
        BackColor = Color.White;

        var title = new Label { Text = "安装 LBEE 进度查看器", Font = new Font("Microsoft YaHei UI", 14f, FontStyle.Bold), AutoSize = true, Location = new Point(20, 16) };
        Controls.Add(title);
        var sub = new Label { Text = "Little Busters! English Edition 已读进度 / 路线提示查看器 · 作者 Oya4me", ForeColor = Color.Gray, AutoSize = true, Location = new Point(22, 52) };
        Controls.Add(sub);

        var lbl = new Label { Text = "安装位置：", AutoSize = true, Location = new Point(20, 88) };
        Controls.Add(lbl);
        pathBox = new TextBox { Location = new Point(20, 110), Width = 406, Text = DefaultDest() };
        Controls.Add(pathBox);
        var browse = new Button { Text = "浏览…", Location = new Point(436, 108), Width = 82, Height = 28 };
        browse.Click += (s, e) => {
            using (var d = new FolderBrowserDialog()) {
                d.Description = "选择安装位置";
                d.SelectedPath = pathBox.Text;
                if (d.ShowDialog(this) == DialogResult.OK) pathBox.Text = d.SelectedPath;
            }
        };
        Controls.Add(browse);

        chkDesktop = new CheckBox { Text = "创建桌面快捷方式", Checked = true, AutoSize = true, Location = new Point(20, 154) };
        chkAuto = new CheckBox { Text = "开机自动启动（登录 Windows 后自动打开本程序）", Checked = false, AutoSize = true, Location = new Point(20, 180) };
        chkRun = new CheckBox { Text = "安装完成后立即运行", Checked = true, AutoSize = true, Location = new Point(20, 206) };
        Controls.Add(chkDesktop);
        Controls.Add(chkAuto);
        Controls.Add(chkRun);

        var tip = new Label { Text = "只会把程序文件解压到上面的目录，不会修改游戏文件或存档。\n卸载：删除安装目录及快捷方式即可。", ForeColor = Color.Gray, AutoSize = true, Location = new Point(20, 238) };
        Controls.Add(tip);

        var ok = new Button { Text = "安装", Location = new Point(332, 292), Width = 88, Height = 36, BackColor = Color.FromArgb(199, 88, 126), ForeColor = Color.White, FlatStyle = FlatStyle.Flat };
        ok.Click += (s, e) => DoInstall();
        Controls.Add(ok);
        var cancel = new Button { Text = "取消", Location = new Point(430, 292), Width = 88, Height = 36 };
        cancel.Click += (s, e) => Close();
        Controls.Add(cancel);
        AcceptButton = ok;
        CancelButton = cancel;
    }

    string DefaultDest() {
        string env = Environment.GetEnvironmentVariable("LBEE_INSTALL_DIR");
        if (!string.IsNullOrEmpty(env)) return env;
        return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "LBEE进度查看器");
    }

    void DoInstall() {
        string dest = pathBox.Text.Trim();
        if (dest.Length == 0) { MessageBox.Show(this, "请填写安装位置。", "提示", MessageBoxButtons.OK, MessageBoxIcon.Information); return; }
        try { dest = Path.GetFullPath(dest); } catch { MessageBox.Show(this, "安装位置格式不对。", "提示", MessageBoxButtons.OK, MessageBoxIcon.Information); return; }
        if (Directory.Exists(dest) && Directory.GetFileSystemEntries(dest).Length > 0) {
            if (MessageBox.Show(this, "这个文件夹已经存在，里面也有文件。\n继续安装会覆盖同名的程序文件，确定吗？", "确认", MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) return;
        }
        try {
            string destExe = Installer.DoExtract(dest);
            if (chkDesktop.Checked) Installer.CreateShortcut(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "LBEE进度查看器.lnk"), destExe, dest);
            if (chkAuto.Checked) Installer.CreateShortcut(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Startup), "LBEE进度查看器.lnk"), destExe, dest);
            MessageBox.Show(this, "安装完成！\n\n已安装到：\n" + dest, "LBEE 进度查看器 · 安装完成", MessageBoxButtons.OK, MessageBoxIcon.Information);
            if (chkRun.Checked) Process.Start(new ProcessStartInfo(destExe) { WorkingDirectory = dest });
            Close();
        } catch (Exception ex) {
            MessageBox.Show(this, "安装失败：" + ex.Message, "LBEE 进度查看器 · 安装包", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }
}

class Installer {
    [STAThread]
    static void Main(string[] args) {
        bool silent = Array.IndexOf(args, "/S") >= 0;
        if (silent) { SilentInstall(); return; }
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new InstallForm());
    }

    public static string DoExtract(string dest) {
        Directory.CreateDirectory(dest);
        using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("app.zip"))
        using (var z = new ZipArchive(s)) {
            foreach (var e in z.Entries) {
                string rel = e.FullName.Replace('/', Path.DirectorySeparatorChar);
                string target = Path.Combine(dest, rel);
                if (e.Name.Length == 0) { Directory.CreateDirectory(target); continue; }
                Directory.CreateDirectory(Path.GetDirectoryName(target));
                e.ExtractToFile(target, true);
            }
        }
        return Path.Combine(dest, "LBEE进度查看器.exe");
    }

    public static void CreateShortcut(string lnkPath, string target, string workdir) {
        try {
            Type t = Type.GetTypeFromProgID("WScript.Shell");
            object ws = Activator.CreateInstance(t);
            object sc = t.InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, ws, new object[] { lnkPath });
            Type sct = sc.GetType();
            sct.InvokeMember("TargetPath", BindingFlags.SetProperty, null, sc, new object[] { target });
            sct.InvokeMember("WorkingDirectory", BindingFlags.SetProperty, null, sc, new object[] { workdir });
            sct.InvokeMember("IconLocation", BindingFlags.SetProperty, null, sc, new object[] { target + ",0" });
            sct.InvokeMember("Save", BindingFlags.InvokeMethod, null, sc, null);
        } catch (Exception) { }
    }

    static void SilentInstall() {
        try {
            string dest = Environment.GetEnvironmentVariable("LBEE_INSTALL_DIR");
            if (string.IsNullOrEmpty(dest)) dest = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "LBEE进度查看器");
            string exe = DoExtract(dest);
            CreateShortcut(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "LBEE进度查看器.lnk"), exe, dest);
            if (Environment.GetEnvironmentVariable("LBEE_NO_AUTOSTART") != "1")
                CreateShortcut(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Startup), "LBEE进度查看器.lnk"), exe, dest);
            if (Environment.GetEnvironmentVariable("LBEE_NO_RUN") != "1")
                Process.Start(new ProcessStartInfo(exe) { WorkingDirectory = dest });
        } catch (Exception) { }
    }
}

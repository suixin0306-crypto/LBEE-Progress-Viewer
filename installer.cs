using System;
using System.IO;
using System.IO.Compression;
using System.Windows.Forms;
using System.Diagnostics;
using System.Reflection;

class Installer {
    [STAThread]
    static void Main(string[] args) {
        bool silent = Array.IndexOf(args, "/S") >= 0;
        if (!silent) {
            var r = MessageBox.Show("要安装「LBEE 进度查看器」吗？\n\n安装位置：%LOCALAPPDATA%\\LBEE进度查看器\n会创建桌面快捷方式并自动启动。\n\n（只读存档，不会修改游戏文件）", "LBEE 进度查看器 · 安装包", MessageBoxButtons.YesNo, MessageBoxIcon.Question);
            if (r != DialogResult.Yes) return;
        }
        try {
            string dest = Environment.GetEnvironmentVariable("LBEE_INSTALL_DIR");
            if (string.IsNullOrEmpty(dest)) dest = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "LBEE进度查看器");
            if (Directory.Exists(dest)) Directory.Delete(dest, true);
            Directory.CreateDirectory(dest);
            using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("app.zip"))
            using (var z = new ZipArchive(s)) z.ExtractToDirectory(dest);
            string exe = Path.Combine(dest, "LBEE进度查看器.exe");
            try {
                Type t = Type.GetTypeFromProgID("WScript.Shell");
                object ws = Activator.CreateInstance(t);
                object sc = t.InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, ws, new object[] { Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "LBEE进度查看器.lnk") });
                Type sct = sc.GetType();
                sct.InvokeMember("TargetPath", BindingFlags.SetProperty, null, sc, new object[] { exe });
                sct.InvokeMember("WorkingDirectory", BindingFlags.SetProperty, null, sc, new object[] { dest });
                sct.InvokeMember("IconLocation", BindingFlags.SetProperty, null, sc, new object[] { exe + ",0" });
                sct.InvokeMember("Save", BindingFlags.InvokeMethod, null, sc, null);
            } catch (Exception) { }
            if (!silent) MessageBox.Show("安装完成！\n\n已解压到：\n" + dest + "\n\n已创建桌面快捷方式「LBEE进度查看器」。\n现在为你打开程序。", "LBEE 进度查看器 · 安装完成", MessageBoxButtons.OK, MessageBoxIcon.Information);
            Process.Start(new ProcessStartInfo(exe) { WorkingDirectory = dest });
        } catch (Exception ex) {
            if (!silent) MessageBox.Show("安装失败：" + ex.Message, "LBEE 进度查看器 · 安装包", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }
}

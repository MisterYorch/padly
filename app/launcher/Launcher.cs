// Remote Trackpad launcher: starts app\server.py --app with no console window.
// Build (no install needed, the compiler ships with Windows):
//   C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /nologo /target:winexe
//     /win32icon:app\icon.ico /out:"Remote Trackpad.exe" app\launcher\Launcher.cs
using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

static class Launcher
{
    [STAThread]
    static int Main()
    {
        string root = AppDomain.CurrentDomain.BaseDirectory;
        string server = Path.Combine(root, "app", "server.py");
        if (!File.Exists(server))
        {
            Fail("No se encuentra app\\server.py junto a este programa.\nDeja Remote Trackpad.exe dentro de su carpeta; para el escritorio usa un acceso directo.");
            return 1;
        }
        string python = FindPython();
        if (python == null)
        {
            Fail("No se encontró Python. Instálalo desde python.org o Microsoft Store y vuelve a abrir Remote Trackpad.");
            return 1;
        }
        var psi = new ProcessStartInfo(python, "\"" + server + "\" --app")
        {
            WorkingDirectory = Path.Combine(root, "app"),
            UseShellExecute = false,
            CreateNoWindow = true,
        };
        Process.Start(psi);
        return 0;
    }

    // python.exe (not pythonw.exe) so the Windows Firewall rule for python.exe applies.
    static string FindPython()
    {
        string cached = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                                     "RemoteTrackpad", "python-path.txt");
        try
        {
            if (File.Exists(cached))
            {
                string p = File.ReadAllText(cached).Trim();
                if (File.Exists(p)) return p;
            }
        }
        catch { }
        foreach (string launcher in new[] { "py.exe", "python.exe" })
        {
            try
            {
                var psi = new ProcessStartInfo(launcher, "-c \"import sys;print(sys.executable)\"")
                {
                    UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true,
                };
                using (var p = Process.Start(psi))
                {
                    string exe = p.StandardOutput.ReadToEnd().Trim();
                    p.WaitForExit(10000);
                    if (p.ExitCode == 0 && File.Exists(exe))
                    {
                        exe = exe.EndsWith("pythonw.exe", StringComparison.OrdinalIgnoreCase)
                            ? exe.Substring(0, exe.Length - 11) + "python.exe" : exe;
                        try { Directory.CreateDirectory(Path.GetDirectoryName(cached)); File.WriteAllText(cached, exe); } catch { }
                        return exe;
                    }
                }
            }
            catch { }
        }
        return null;
    }

    static void Fail(string msg)
    {
        MessageBox.Show(msg, "Remote Trackpad", MessageBoxButtons.OK, MessageBoxIcon.Warning);
    }
}

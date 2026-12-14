using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

class FacePrivacy {
    [STAThread]
    static int Main(string[] args) {
        string root = AppDomain.CurrentDomain.BaseDirectory;
        bool test = args.Length == 1 && args[0] == "--self-test";
        try {
            var py = Path.Combine(root, "runtime", test ? "python.exe" : "pythonw.exe");
            var start = new ProcessStartInfo(py, "-B -X utf8 src/portable.py" + (test ? " --self-test" : ""));
            start.WorkingDirectory = root;
            start.UseShellExecute = false;
            start.CreateNoWindow = true;
            using (var proc = Process.Start(start)) {
                if (!test) return 0;
                proc.WaitForExit();
                return proc.ExitCode;
            }
        } catch (Exception e) {
            if (!test) MessageBox.Show(e.Message + "\nExtract the whole ZIP before starting.", "FacePrivacy");
            return 1;
        }
    }
}

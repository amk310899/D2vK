// Запуск «Дюны 2000» с нужным разрешением. В меню игры «Разрешение экрана» пишет код в SerialComPort и закрывает игру;
// эта программа ставит размер и экраны под него и открывает игру снова. Неизвестный размер заменяется ближайшим.
// Сборка: csc /target:winexe /win32icon:dune.ico /out:Dune2000MK.exe Dune2000MK.cs
using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("Дюна 2000 — Издание Михаила Александровича")]
[assembly: AssemblyProduct("Дюна 2000 — Издание Михаила Александровича")]
[assembly: AssemblyVersion("1.2.0.0")]

static class Program
{
    static readonly int[][] Sizes = { new[] {640, 480}, new[] {800, 600}, new[] {1024, 768}, new[] {1280, 720}, new[] {1600, 900}, new[] {1920, 1080} };
    const int Code = 101, Default = 3;

    [DllImport("kernel32", CharSet = CharSet.Ansi)] static extern uint GetPrivateProfileInt(string s, string k, int d, string f);
    [DllImport("kernel32", CharSet = CharSet.Ansi)] static extern bool WritePrivateProfileString(string s, string k, string v, string f);

    static int Nearest(int w, int h)
    {
        int best = Default, d = int.MaxValue;
        for (int i = 0; i < Sizes.Length; i++) { int q = Math.Abs(Sizes[i][0] - w) + Math.Abs(Sizes[i][1] - h); if (q < d) { d = q; best = i; } }
        return best;
    }

    static void CopyDir(string a, string b)
    {
        foreach (string f in Directory.GetFiles(a)) File.Copy(f, Path.Combine(b, Path.GetFileName(f)), true);
    }

    [STAThread]
    static int Main(string[] args)
    {
        string dir = AppDomain.CurrentDomain.BaseDirectory, ini = Path.Combine(dir, "dune2000.ini"), mark = Path.Combine(dir, "mkres", "current.txt");
        bool prepareOnly = args.Length > 0 && args[0] == "/prepare", first = true;                       // /prepare — для проверки сборки
        bool mine; using (Mutex m = new Mutex(true, "Dune2000MK", out mine))
        {
            if (!mine) return 0;
            try
            {
                while (true)
                {
                    int code = (int)GetPrivateProfileInt("MultiPlayer", "SerialComPort", 1, ini) - Code; bool chosen = code >= 0 && code < Sizes.Length;
                    if (!first && !chosen) return 0;                                                     // обычный выход из игры
                    int i = chosen ? code : Nearest((int)GetPrivateProfileInt("Options", "GameWidth", 0, ini), (int)GetPrivateProfileInt("Options", "GameHeight", 0, ini));
                    string name = Sizes[i][0] + "x" + Sizes[i][1];
                    WritePrivateProfileString("MultiPlayer", "SerialComPort", "1", ini);
                    WritePrivateProfileString("Options", "GameWidth", Sizes[i][0].ToString(), ini); WritePrivateProfileString("Options", "GameHeight", Sizes[i][1].ToString(), ini);
                    WritePrivateProfileString(null, null, null, ini);
                    if (!File.Exists(mark) || File.ReadAllText(mark) != name)
                    {
                        foreach (string q in new[] {"UI_GFX", "UI_DATA"}) CopyDir(Path.Combine(dir, "mkres", name, q), Path.Combine(dir, "data", q));
                        File.WriteAllText(mark, name);
                    }
                    if (prepareOnly) return 0;
                    first = false;
                    ProcessStartInfo p = new ProcessStartInfo(Path.Combine(dir, "DUNE2000.EXE")); p.WorkingDirectory = dir; p.UseShellExecute = true;                  // как с ярлыка: при прямом запуске игра закрывается
                    using (Process g = Process.Start(p)) g.WaitForExit();
                    for (int t = 0; t < 40 && Process.GetProcessesByName("Dune2000.dat").Length > 0; t++) Thread.Sleep(250);
                }
            }
            catch (Exception e)
            {
                MessageBox.Show("Не удалось запустить игру.\n\n" + e.Message, "Дюна 2000", MessageBoxButtons.OK, MessageBoxIcon.Error); return 1;
            }
        }
    }
}

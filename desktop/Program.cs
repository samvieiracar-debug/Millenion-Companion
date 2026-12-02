using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Security.Principal;
using System.Text;
using System.Threading;
using System.Windows.Forms;

namespace MillenniumCompanion;

internal static class Program
{
    [STAThread]
    private static void Main(string[] arguments)
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);

        try
        {
            var options = new DesktopOptions(arguments);
            var instanceName = options.InstanceName;
            using var activate = new EventWaitHandle(false, EventResetMode.AutoReset, instanceName + ".Activate");
            using var exclusive = new Mutex(false, instanceName);
            if (!Acquire(exclusive))
            {
                activate.Set();
                return;
            }

            string pendingUpdate;
            try
            {
                using var window = new DesktopWindow(options, activate);
                Application.Run(window);
                pendingUpdate = window.PendingUpdate;
            }
            finally
            {
                exclusive.ReleaseMutex();
            }
            if (pendingUpdate != null)
                CompanionInstaller.Open(pendingUpdate);
        }
        catch (Exception error)
        {
            MessageBox.Show(error.Message, "Millennium Companion", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }

    private static bool Acquire(Mutex mutex)
    {
        try { return mutex.WaitOne(0); }
        catch (AbandonedMutexException) { return true; }
    }
}

internal sealed class DesktopOptions
{
    public DesktopOptions(string[] arguments)
    {
        var options = new Dictionary<string, string>(StringComparer.Ordinal);
        for (int index = 0; index < arguments.Length; index++)
        {
            var entry = arguments[index].Split(new[] { '=' }, 2);
            var key = entry[0];
            if (key != "--port" && key != "--save" && key != "--db" && key != "--game-dir")
                throw new ArgumentException("Opção desconhecida da janela Millennium Companion: " + key);
            var value = entry.Length == 2 ? entry[1] : ++index < arguments.Length ? arguments[index] : "";
            if (string.IsNullOrWhiteSpace(value) || options.ContainsKey(key))
                throw new ArgumentException("Informe um único valor para " + key + ".");
            options.Add(key, key == "--port" ? value : Path.GetFullPath(value));
        }

        Port = 8768;
        if (options.TryGetValue("--port", out var portText))
        {
            if (!int.TryParse(portText, NumberStyles.None, CultureInfo.InvariantCulture, out int port)
                || port < 1 || port > 65535)
                throw new ArgumentException("Informe uma porta de rede de 1 a 65535.");
            Port = port;
        }

        DataDirectory = options.TryGetValue("--db", out var database)
            ? database + ".desktop"
            : Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "MillenniumCompanion");
        using var identity = WindowsIdentity.GetCurrent();
        using var digest = SHA256.Create();
        var keyBytes = Encoding.UTF8.GetBytes(identity.User.Value + "|" + DataDirectory.ToUpperInvariant());
        InstanceName = @"Local\MillenniumCompanion." + BitConverter.ToString(digest.ComputeHash(keyBytes)).Replace("-", "");
        ServerArguments = "--desktop " + string.Join(" ", options.Select(item => item.Key + " " + Quote(item.Value)));
    }

    public string DataDirectory { get; }
    public string InstanceName { get; }
    public string ServerArguments { get; }
    public int Port { get; }

    private static string Quote(string value)
    {
        // Windows argument quoting doubles trailing slashes and escapes literal quotes.
        var result = new StringBuilder("\"");
        var slashes = 0;
        foreach (char character in value)
        {
            if (character == '\\')
            {
                slashes++;
                continue;
            }

            result.Append('\\', character == '"' ? slashes * 2 + 1 : slashes);
            result.Append(character);
            slashes = 0;
        }
        return result.Append('\\', slashes * 2).Append('"').ToString();
    }
}

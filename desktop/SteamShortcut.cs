using System;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Windows.Forms;

namespace MillenniumCompanion;

internal static class SteamShortcut
{
    private const string GameExecutable = "YuGiOh.exe";
    private const string SteamAddGame = "steam://open/addnonsteamgame";

    public static string Open(IWin32Window owner, string gameDirectory)
    {
        var executable = FindExecutable(gameDirectory);
        if (executable == null)
        {
            using var picker = new OpenFileDialog
            {
                Title = "Escolha o executável de Yu-Gi-Oh!",
                Filter = "Yu-Gi-Oh! (YuGiOh.exe)|YuGiOh.exe",
                CheckFileExists = true,
                CheckPathExists = true,
                RestoreDirectory = true,
                InitialDirectory = Directory.Exists(gameDirectory) ? gameDirectory : ""
            };
            if (picker.ShowDialog(owner) != DialogResult.OK)
                return null;
            if (!string.Equals(Path.GetFileName(picker.FileName), GameExecutable, StringComparison.OrdinalIgnoreCase)
                || !File.Exists(picker.FileName))
                throw new InvalidOperationException("Selecione o arquivo YuGiOh.exe da instalação do jogo.");
            executable = picker.FileName;
        }

        try
        {
            Clipboard.SetDataObject(executable, true, 4, 50);
        }
        catch (ExternalException error)
        {
            throw new InvalidOperationException("Não foi possível copiar o caminho do jogo. Tente novamente.", error);
        }

        try
        {
            using var steam = Process.Start(new ProcessStartInfo(SteamAddGame) { UseShellExecute = true });
        }
        catch (Win32Exception error)
        {
            throw new InvalidOperationException("O caminho foi copiado. Abra a Steam e escolha Adicionar um jogo não Steam.", error);
        }
        return executable;
    }

    private static string FindExecutable(string directory)
    {
        if (!Directory.Exists(directory))
            return null;
        var executable = Path.Combine(directory, GameExecutable);
        return File.Exists(executable) ? Path.GetFullPath(executable) : null;
    }
}

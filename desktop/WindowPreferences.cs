using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Web.Script.Serialization;

namespace MillenniumCompanion;

internal sealed class WindowPreferences
{
    public WindowPreferences() { }

    public string Mode { get; set; } = "windowed";
    public string Resolution { get; set; } = "auto";
    public string Aspect { get; set; } = "auto";
    public string ReturnMode { get; set; } = "windowed";

    [ScriptIgnore]
    public bool IsValid =>
        (Mode == "windowed" || Mode == "borderless" || Mode == "fullscreen")
        && (ReturnMode == "windowed" || ReturnMode == "borderless")
        && (Resolution == "auto" || Resolutions.ContainsKey(Resolution ?? ""))
        && (Aspect == "auto" || Aspects.ContainsKey(Aspect ?? ""));

    private static readonly Dictionary<string, Size> Resolutions = new Dictionary<string, Size>
    {
        ["1280x720"] = new Size(1280, 720),
        ["1600x900"] = new Size(1600, 900),
        ["1920x1080"] = new Size(1920, 1080),
        ["2560x1440"] = new Size(2560, 1440),
        ["3840x2160"] = new Size(3840, 2160)
    };
    private static readonly Dictionary<string, double> Aspects = new Dictionary<string, double>
    {
        ["16:9"] = 16.0 / 9,
        ["16:10"] = 16.0 / 10,
        ["21:9"] = 21.0 / 9,
        ["4:3"] = 4.0 / 3
    };

    public static WindowPreferences Load(string file, JavaScriptSerializer serializer)
    {
        try
        {
            if (new FileInfo(file).Length <= serializer.MaxJsonLength)
            {
                var stored = serializer.Deserialize<WindowPreferences>(File.ReadAllText(file));
                if (stored?.IsValid == true)
                    return stored;
            }
        }
        catch (ArgumentException) { }
        catch (InvalidOperationException) { }
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
        return new WindowPreferences();
    }

    public void Save(string file, JavaScriptSerializer serializer)
    {
        var temporary = file + ".tmp";
        try
        {
            File.WriteAllText(temporary, serializer.Serialize(this));
            if (File.Exists(file))
                File.Replace(temporary, file, null);
            else
                File.Move(temporary, file);
        }
        finally
        {
            if (File.Exists(temporary))
                File.Delete(temporary);
        }
    }

    public Size Fit(Size available)
    {
        var hasResolution = Resolutions.TryGetValue(Resolution, out var requested);
        if (!hasResolution)
            requested = available;
        bool explicitAspect = Aspects.TryGetValue(Aspect, out double ratio);
        if (!explicitAspect && !hasResolution)
            return available;
        if (!explicitAspect)
            ratio = (double)requested.Width / Math.Max(1, requested.Height);

        var width = Math.Min(available.Width, requested.Width);
        var height = Math.Min(available.Height, requested.Height);
        if (width > ratio * height)
            width = (int)Math.Round(ratio * height);
        else
            height = (int)Math.Round(width / ratio);
        return new Size(width, height);
    }
}

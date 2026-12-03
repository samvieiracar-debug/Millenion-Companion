using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Http;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;

namespace MillenniumCompanion;

internal sealed class DesktopUpdates
{
    internal const string DefaultRepository = "https://github.com/samvieiracar-debug/Millenion-Companion";
    internal const string Channel = "millennium-update";
    private readonly JavaScriptSerializer json = new JavaScriptSerializer { MaxJsonLength = 1_048_576 };
    private readonly string preferencesFile;
    private readonly string installer;
    private readonly GitHubUpdates feed;
    private readonly Version installed;
    private readonly string appVersion;
    private CompanionRelease release;
    private string repository;
    private string status = "idle";
    private string error;
    private int percent;

    public DesktopUpdates(string dataDirectory)
        : this(dataDirectory, Assembly.GetExecutingAssembly().GetName().Version, new GitHubUpdates()) { }

    internal DesktopUpdates(string dataDirectory, Version installed, GitHubUpdates feed)
    {
        preferencesFile = Path.Combine(dataDirectory, "update-source.json");
        installer = Path.Combine(dataDirectory, "updates", "MillenniumCompanion-update.msi");
        this.feed = feed;
        this.installed = new Version(installed.Major, installed.Minor, Math.Max(0, installed.Build));
        appVersion = typeof(DesktopUpdates).Assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion;
        repository = LoadRepository();
        DiscardOldInstaller(installer);
        TryDelete(installer + ".part");
    }

    public event Action Changed;

    public object State => new
    {
        channel = Channel,
        type = "state",
        repository,
        defaultRepository = DefaultRepository,
        installed = appVersion,
        latest = release?.DisplayVersion,
        status,
        error,
        percent,
    };

    private bool Busy => status == "checking" || status == "downloading" || status == "launching";

    private string LoadRepository()
    {
        try
        {
            var file = new FileInfo(preferencesFile);
            if (file.Exists && file.Length <= 1024)
                return GitHubUpdates.NormalizeRepository(json.Deserialize<string>(File.ReadAllText(preferencesFile)))
                    ?? DefaultRepository;
        }
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
        catch (ArgumentException) { }
        catch (InvalidOperationException) { }
        return DefaultRepository;
    }

    public async Task ChangeRepositoryAsync(string input, CancellationToken cancellation)
    {
        if (Busy) return;
        var normalized = GitHubUpdates.NormalizeRepository(input);
        if (normalized == null)
        {
            error = "invalid_repository";
            Changed?.Invoke();
            return;
        }

        string temporary = preferencesFile + ".tmp";
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(preferencesFile));
            File.WriteAllText(temporary, json.Serialize(normalized));
            if (File.Exists(preferencesFile))
                File.Replace(temporary, preferencesFile, null);
            else
                File.Move(temporary, preferencesFile);
            repository = normalized;
        }
        catch (Exception exception) when (exception is IOException || exception is UnauthorizedAccessException)
        {
            error = "save_failed";
            Changed?.Invoke();
            return;
        }
        finally
        {
            TryDelete(temporary);
        }

        await CheckAsync(cancellation);
    }

    public async Task CheckAsync(CancellationToken cancellation)
    {
        if (Busy) return;
        release = null;
        SetStatus("checking");
        try
        {
            var result = await feed.LatestAsync(repository, installed, cancellation);
            release = result.Release;
            SetStatus(result.Status);
        }
        catch (OperationCanceledException) when (cancellation.IsCancellationRequested) { }
        catch (Exception exception) when (IsUpdateFailure(exception))
        {
            SetStatus("unavailable", "check_failed");
        }
    }

    public async Task<string> PrepareInstallerAsync(CancellationToken cancellation)
    {
        if (Busy || release == null) return null;
        var candidate = release;
        percent = 0;
        SetStatus("downloading");
        var temporary = installer + ".part";
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(installer));
            var progress = new Progress<int>(value =>
            {
                if (status != "downloading" || value == percent) return;
                percent = value;
                Changed?.Invoke();
            });
            await feed.DownloadAsync(candidate, temporary, progress, cancellation);
            await Task.Run(() => CompanionInstaller.Verify(temporary, candidate.Version), cancellation);
            cancellation.ThrowIfCancellationRequested();
            if (File.Exists(installer))
                File.Replace(temporary, installer, null);
            else
                File.Move(temporary, installer);
            SetStatus("launching");
            return installer;
        }
        catch (OperationCanceledException) when (cancellation.IsCancellationRequested) { return null; }
        catch (InvalidDataException)
        {
            SetStatus("available", "invalid_installer");
            return null;
        }
        catch (Exception exception) when (IsUpdateFailure(exception))
        {
            SetStatus("available", "download_failed");
            return null;
        }
        finally
        {
            TryDelete(temporary);
        }
    }

    private void SetStatus(string next, string failure = null)
    {
        status = next;
        error = failure;
        Changed?.Invoke();
    }

    private static bool IsUpdateFailure(Exception exception) =>
        exception is IOException || exception is UnauthorizedAccessException || exception is HttpRequestException
        || exception is InvalidDataException || exception is OperationCanceledException
        || exception is ArgumentException || exception is InvalidOperationException;

    private static void TryDelete(string path)
    {
        try { File.Delete(path); }
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
    }

    private static void DiscardOldInstaller(string path)
    {
        try
        {
            // Give an installer opened by a previous run time to take ownership of the file.
            if (File.GetLastWriteTimeUtc(path) < DateTime.UtcNow.AddMinutes(-15))
                TryDelete(path);
        }
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
    }
}

internal sealed class CompanionRelease
{
    public CompanionRelease(Version version, string tag, Uri download, long size, string sha256)
    {
        Version = version;
        DisplayVersion = string.IsNullOrWhiteSpace(tag) || tag.Length > 80 ? null : tag;
        Download = download;
        Size = size;
        Sha256 = sha256;
    }

    public Version Version { get; }
    public string DisplayVersion { get; }
    public Uri Download { get; }
    public long Size { get; }
    public string Sha256 { get; }
}

internal sealed class GitHubUpdates
{
    private const string ManifestName = "millennium-update.json";
    private const long MaximumInstallerSize = 256 * 1024 * 1024;
    private static readonly Regex RepositoryPattern = new Regex(
        @"\A(?:https://github\.com/)?([a-z0-9][a-z0-9-]{0,38})/([a-z0-9_.-]{1,104})/?\z",
        RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);
    private static readonly Regex InstallerPattern = new Regex(
        @"\AMillenniumCompanion-(\d{1,3}\.\d{1,3}\.\d{1,5})-x64\.msi\z", RegexOptions.CultureInvariant);
    private static readonly Regex DigestPattern = new Regex(@"\Asha256:([0-9a-f]{64})\z",
        RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);
    private static readonly HashSet<string> DownloadHosts = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
    {
        "github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com",
        "github-releases.githubusercontent.com",
    };
    private static readonly HttpClient DefaultClient = new HttpClient(new HttpClientHandler { AllowAutoRedirect = false })
    {
        MaxResponseContentBufferSize = 1_048_576,
    };

    private readonly HttpClient client;
    public GitHubUpdates(HttpClient client = null) { this.client = client ?? DefaultClient; }

    internal static string NormalizeRepository(string input)
    {
        if (input == null || input.Length > 250) return null;
        var match = RepositoryPattern.Match(input.Trim());
        if (!match.Success) return null;
        var name = match.Groups[2].Value;
        if (name.EndsWith(".git", StringComparison.OrdinalIgnoreCase))
            name = name.Substring(0, name.Length - 4);
        if (name.Length == 0 || name.Length > 100 || name == "." || name == "..") return null;
        return "https://github.com/" + match.Groups[1].Value + "/" + name;
    }

    public async Task<(string Status, CompanionRelease Release)> LatestAsync(
        string repository, Version installed, CancellationToken cancellation)
    {
        var slug = new Uri(repository).AbsolutePath;
        if (string.Equals(repository, DesktopUpdates.DefaultRepository, StringComparison.OrdinalIgnoreCase))
        {
            var published = await OfficialManifestAsync(repository, slug, installed, cancellation).ConfigureAwait(false);
            if (published.HasValue) return published.Value;
        }

        var api = "https://api.github.com/repos" + slug;
        using var timeout = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
        timeout.CancelAfter(TimeSpan.FromSeconds(8));
        using var request = Request(new Uri(api + "/releases/latest"), true);
        using var reply = await client.SendAsync(request, timeout.Token).ConfigureAwait(false);
        if (IsRateLimited(reply)) return ("rate_limited", null);
        if (reply.StatusCode == HttpStatusCode.NotFound)
        {
            using var probe = Request(new Uri(api), true);
            using var exists = await client.SendAsync(probe, HttpCompletionOption.ResponseHeadersRead, timeout.Token)
                .ConfigureAwait(false);
            if (IsRateLimited(exists)) return ("rate_limited", null);
            return (exists.IsSuccessStatusCode ? "no_release" : "repository_unavailable", null);
        }
        reply.EnsureSuccessStatusCode();
        var body = await reply.Content.ReadAsStringAsync().ConfigureAwait(false);
        return SelectRelease(body, slug, installed);
    }

    private async Task<(string Status, CompanionRelease Release)?> OfficialManifestAsync(
        string repository, string slug, Version installed, CancellationToken cancellation)
    {
        var address = new Uri(repository + "/releases/latest/download/" + ManifestName);
        using var timeout = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
        timeout.CancelAfter(TimeSpan.FromSeconds(8));
        try
        {
            using var reply = await OpenReleaseAssetAsync(address, HttpCompletionOption.ResponseContentRead, timeout.Token)
                .ConfigureAwait(false);
            if (!reply.IsSuccessStatusCode) return null;
            var body = await reply.Content.ReadAsStringAsync().ConfigureAwait(false);
            var result = SelectRelease(body, slug, installed);
            if (result.Status == "available" || result.Status == "current") return result;
        }
        catch (HttpRequestException) { }
        catch (OperationCanceledException) when (!cancellation.IsCancellationRequested) { }
        catch (InvalidDataException) { }
        catch (ArgumentException) { }
        catch (InvalidOperationException) { }

        // Older releases don't contain the manifest. The API can still describe their MSI.
        return null;
    }

    private static bool IsRateLimited(HttpResponseMessage reply)
    {
        if ((int)reply.StatusCode == 429) return true;
        return reply.StatusCode == HttpStatusCode.Forbidden
            && (reply.Headers.RetryAfter != null
                || reply.Headers.TryGetValues("X-RateLimit-Remaining", out var values)
                && values.Contains("0"));
    }

    internal static (string Status, CompanionRelease Release) SelectRelease(string body, string slug, Version installed)
    {
        var json = new JavaScriptSerializer { MaxJsonLength = 1_048_576, RecursionLimit = 20 };
        var data = json.Deserialize<Dictionary<string, object>>(body);
        if (data == null || !(Field(data, "draft") is bool draft) || !(Field(data, "prerelease") is bool preview))
            throw new InvalidDataException("Metadados da release inválidos.");
        if (draft || preview) return ("no_release", null);
        if (!(Field(data, "assets") is IList assets)) return ("no_installer", null);
        var tag = Field(data, "tag_name") as string;
        Version newest = null;
        CompanionRelease candidate = null;
        foreach (var item in assets)
        {
            if (!(item is Dictionary<string, object> asset) || !(Field(asset, "name") is string name)) continue;
            var match = InstallerPattern.Match(name);
            if (!match.Success || !Version.TryParse(match.Groups[1].Value, out var version) ||
                version.Major > 255 || version.Minor > 255 || version.Build > 65535 || (newest != null && version < newest))
                continue;

            if (newest == null || version > newest)
            {
                newest = version;
                candidate = null;
            }

            var size = Field(asset, "size");
            var length = size is int small ? small : size is long large ? large : 0;
            var digest = DigestPattern.Match(Field(asset, "digest") as string ?? "");
            var prefix = slug + "/releases/download/";
            if (length <= 0 || length > MaximumInstallerSize || !digest.Success
                || !Uri.TryCreate(Field(asset, "browser_download_url") as string, UriKind.Absolute, out var download)
                || !TrustedDownload(download) || download.Host != "github.com"
                || !download.AbsolutePath.StartsWith(prefix, StringComparison.OrdinalIgnoreCase)
                || !download.AbsolutePath.EndsWith("/" + name, StringComparison.Ordinal))
                continue;
            candidate = new CompanionRelease(version, tag, download, length, digest.Groups[1].Value);
        }
        if (newest == null) return ("no_installer", null);
        if (newest <= installed) return ("current", null);
        return candidate == null ? ("unverified", null) : ("available", candidate);
    }

    public async Task DownloadAsync(CompanionRelease release, string file, IProgress<int> progress, CancellationToken cancellation)
    {
        using var timeout = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
        timeout.CancelAfter(TimeSpan.FromMinutes(5));
        var token = timeout.Token;
        using var reply = await OpenReleaseAssetAsync(release.Download, HttpCompletionOption.ResponseHeadersRead, token)
            .ConfigureAwait(false);
        reply.EnsureSuccessStatusCode();
        var declared = reply.Content.Headers.ContentLength;
        if (declared.HasValue && declared.Value != release.Size)
            throw new InvalidDataException("Tamanho do MSI divergente.");

        using var stream = await reply.Content.ReadAsStreamAsync().ConfigureAwait(false);
        using var output = new FileStream(file, FileMode.Create, FileAccess.Write, FileShare.None, 65536, true);
        using var sha = SHA256.Create();
        var buffer = new byte[65536];
        long total = 0;
        var last = 0;
        for (int read; (read = await stream.ReadAsync(buffer, 0, buffer.Length, token).ConfigureAwait(false)) > 0;)
        {
            total += read;
            if (total > release.Size)
                throw new InvalidDataException("Tamanho do MSI divergente.");
            sha.TransformBlock(buffer, 0, read, null, 0);
            await output.WriteAsync(buffer, 0, read, token).ConfigureAwait(false);
            var percent = (int)(total * 100 / release.Size);
            if (percent > last)
            {
                last = percent;
                progress.Report(percent);
            }
        }
        sha.TransformFinalBlock(Array.Empty<byte>(), 0, 0);
        var digest = BitConverter.ToString(sha.Hash).Replace("-", "");
        if (total != release.Size || !string.Equals(digest, release.Sha256, StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException("Hash SHA-256 do MSI divergente.");
    }

    private async Task<HttpResponseMessage> OpenReleaseAssetAsync(
        Uri address, HttpCompletionOption completion, CancellationToken token)
    {
        for (var hops = 0; hops < 5 && TrustedDownload(address); hops++)
        {
            using var request = Request(address, false);
            var reply = await client.SendAsync(request, completion, token).ConfigureAwait(false);
            var code = (int)reply.StatusCode;
            if (code != 301 && code != 302 && code != 303 && code != 307 && code != 308)
                return reply;
            var redirect = reply.Headers.Location;
            reply.Dispose();
            if (redirect == null) break;
            address = redirect.IsAbsoluteUri ? redirect : new Uri(address, redirect);
        }
        throw new InvalidDataException("Redirecionamento do arquivo da release não autorizado.");
    }

    private static bool TrustedDownload(Uri url) =>
        url.Scheme == Uri.UriSchemeHttps && url.IsDefaultPort && string.IsNullOrEmpty(url.UserInfo)
        && DownloadHosts.Contains(url.Host);

    private static object Field(Dictionary<string, object> data, string field) =>
        data.TryGetValue(field, out var value) ? value : null;

    private static HttpRequestMessage Request(Uri uri, bool api)
    {
        var request = new HttpRequestMessage(HttpMethod.Get, uri);
        request.Headers.UserAgent.ParseAdd("MillenniumCompanion-Updater");
        if (api)
            request.Headers.Accept.ParseAdd("application/vnd.github+json");
        return request;
    }
}

internal static class CompanionInstaller
{
    internal const string UpgradeCode = "{C0CA6084-21DC-4756-AD58-E9917CE51F06}";

    public static void Verify(string path, Version version)
    {
        if (MsiOpenDatabase(path, IntPtr.Zero, out var database) != 0)
            throw new InvalidDataException("Arquivo MSI inválido.");
        try
        {
            if (ReadProperty(database, "ProductName") != "Millennium Companion"
                || !string.Equals(ReadProperty(database, "UpgradeCode"), UpgradeCode, StringComparison.OrdinalIgnoreCase)
                || !Version.TryParse(ReadProperty(database, "ProductVersion"), out var actual)
                || actual != version)
                throw new InvalidDataException("O MSI não corresponde à versão do Millennium Companion.");
        }
        finally { MsiCloseHandle(database); }
    }

    public static void Open(string installer)
    {
        var executable = Path.Combine(Environment.SystemDirectory, "msiexec.exe");
        using var process = Process.Start(new ProcessStartInfo(executable, "/i \"" + installer + "\" /norestart")
        {
            UseShellExecute = true,
        });
        if (process == null)
            throw new InvalidOperationException("Não foi possível abrir o instalador da atualização.");
    }

    private static string ReadProperty(uint database, string name)
    {
        string query = "SELECT \x60Value\x60 FROM \x60Property\x60 WHERE \x60Property\x60 = '" + name + "'";
        if (MsiDatabaseOpenView(database, query, out var view) != 0) return null;
        try
        {
            if (MsiViewExecute(view, 0) != 0 || MsiViewFetch(view, out var record) != 0) return null;
            try
            {
                var length = 256u;
                var value = new StringBuilder((int)length);
                return MsiRecordGetString(record, 1, value, ref length) == 0 ? value.ToString() : null;
            }
            finally { MsiCloseHandle(record); }
        }
        finally { MsiCloseHandle(view); }
    }

    [DllImport("msi.dll", EntryPoint = "MsiOpenDatabaseW", CharSet = CharSet.Unicode, ExactSpelling = true)]
    private static extern uint MsiOpenDatabase(string path, IntPtr mode, out uint database);
    [DllImport("msi.dll", EntryPoint = "MsiDatabaseOpenViewW", CharSet = CharSet.Unicode, ExactSpelling = true)]
    private static extern uint MsiDatabaseOpenView(uint database, string query, out uint view);
    [DllImport("msi.dll")]
    private static extern uint MsiViewExecute(uint view, uint record);
    [DllImport("msi.dll")]
    private static extern uint MsiViewFetch(uint view, out uint record);
    [DllImport("msi.dll", EntryPoint = "MsiRecordGetStringW", CharSet = CharSet.Unicode, ExactSpelling = true)]
    private static extern uint MsiRecordGetString(uint record, uint field, StringBuilder value, ref uint size);
    [DllImport("msi.dll")]
    private static extern uint MsiCloseHandle(uint handle);
}

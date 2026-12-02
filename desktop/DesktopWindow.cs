using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

namespace MillenniumCompanion;

internal sealed class DesktopWindow : Form
{
    private const string Channel = "millennium-window";
    private const string SaveChannel = "millennium-save";
    private readonly JavaScriptSerializer serializer = new JavaScriptSerializer { MaxJsonLength = 4096, RecursionLimit = 8 };
    private readonly WebView2 view = new WebView2 { Visible = false, DefaultBackgroundColor = Color.FromArgb(17, 17, 20) };
    private readonly Label loading = new Label
    {
        Dock = DockStyle.Fill,
        Text = "Abrindo Millennium Companion…",
        TextAlign = ContentAlignment.MiddleCenter,
        ForeColor = Color.Gainsboro
    };
    private readonly CancellationTokenSource lifetime = new CancellationTokenSource();
    private BackendProcess server;
    private readonly DesktopOptions options;
    private readonly DesktopUpdates updates;
    private readonly EventWaitHandle activate;
    private readonly string preferencesFile;
    private RegisteredWaitHandle activationRegistration;
    private WindowPreferences preferences;
    private Uri localPage;
    private string monitor;
    private bool closing;
    private bool placing;
    private bool failureShown;
    private bool choosingPath;
    private bool restartingServer;

    public DesktopWindow(DesktopOptions options, EventWaitHandle activate)
    {
        this.options = options;
        this.activate = activate;
        updates = new DesktopUpdates(options.DataDirectory);
        updates.Changed += SendUpdateState;
        server = CreateServer();
        preferencesFile = Path.Combine(options.DataDirectory, "window.json");
        preferences = WindowPreferences.Load(preferencesFile, serializer);

        Text = "Millennium Companion";
        Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        BackColor = Color.FromArgb(17, 17, 20);
        AutoScaleMode = AutoScaleMode.Dpi;
        StartPosition = FormStartPosition.Manual;
        Controls.Add(loading);
        Controls.Add(view);
        ApplyPlacement(Screen.FromPoint(Cursor.Position));
        Shown += Start;
        LocationChanged += (_, __) => RefreshMonitor();
        Resize += (_, __) => ResizeWebView();
        DpiChanged += (_, __) => SendState();
        Microsoft.Win32.SystemEvents.DisplaySettingsChanged += DisplaySettingsChanged;
    }

    public string PendingUpdate { get; private set; }

    private BackendProcess CreateServer()
    {
        var backend = new BackendProcess(options);
        backend.Exited += (_, __) => QueueUi(() =>
        {
            if (ReferenceEquals(backend, server) && !restartingServer)
                Fail("O servidor local foi encerrado. Abra o Companion novamente.");
        });
        return backend;
    }

    private async void Start(object sender, EventArgs args)
    {
        activationRegistration = ThreadPool.RegisterWaitForSingleObject(activate, (_, __) => QueueUi(ActivateWindow), null, Timeout.Infinite, false);
        try
        {
            CoreWebView2Environment.GetAvailableBrowserVersionString();
            Directory.CreateDirectory(options.DataDirectory);
            _ = updates.CheckAsync(lifetime.Token);
            var port = await server.StartAsync(lifetime.Token);
            localPage = new Uri("http://127.0.0.1:" + port + "/");
            var engine = await CoreWebView2Environment.CreateAsync(userDataFolder: Path.Combine(options.DataDirectory, "webview2"));
            if (closing) return;
            await view.EnsureCoreWebView2Async(engine);
            if (closing) return;
            var core = view.CoreWebView2;
            core.Settings.AreBrowserAcceleratorKeysEnabled = false;
            core.NavigationStarting += Navigate;
            core.FrameNavigationStarting += (_, args2) => args2.Cancel = !IsLocal(args2.Uri);
            core.NewWindowRequested += NewWindow;
            core.WebMessageReceived += ReceiveMessage;
            core.NavigationCompleted += (_, result) =>
            {
                if (result.IsSuccess) return;
                if (result.WebErrorStatus != CoreWebView2WebErrorStatus.OperationCanceled)
                    loading.Text = "Não foi possível carregar a página local do Companion.";
            };
            await core.AddScriptToExecuteOnDocumentCreatedAsync(
                @"document.addEventListener('keydown', event => {
                    if (event.repeat || event.ctrlKey || event.altKey || event.metaKey || event.shiftKey) return;
                    let action;
                    if (event.key === 'F11') {
                        action = 'toggle-fullscreen';
                        event.preventDefault();
                    } else if (event.key === 'Escape' && !document.fullscreenElement && !document.querySelector('dialog[open]')) {
                        action = 'exit-fullscreen';
                    }
                    if (action) window.chrome.webview.postMessage({ channel: 'millennium-window', action });
                }, true);");
            if (closing) return;
            core.NavigationCompleted += RevealPage;
            core.Navigate(localPage.AbsoluteUri);
        }
        catch (WebView2RuntimeNotFoundException)
        {
            Fail("O Microsoft Edge WebView2 Runtime é necessário para abrir a janela. Instale o Evergreen Runtime pelo site da Microsoft e abra o Companion novamente.");
        }
        catch (OperationCanceledException) when (closing) { }
        catch (Exception error)
        {
            if (!closing)
                Fail("Não foi possível abrir a janela do Millennium Companion.\n\n" + error.Message);
        }
    }

    private void RevealPage(object sender, CoreWebView2NavigationCompletedEventArgs result)
    {
        if (!result.IsSuccess || closing)
            return;
        view.Visible = true;
        loading.Visible = false;
        view.BringToFront();
        view.Focus();
        view.CoreWebView2.NavigationCompleted -= RevealPage;
    }

    private bool IsLocal(string address) =>
        localPage != null && Uri.TryCreate(address, UriKind.Absolute, out var uri)
        && uri.Scheme == Uri.UriSchemeHttp && uri.Host == localPage.Host && uri.Port == localPage.Port
        && string.IsNullOrEmpty(uri.UserInfo);

    private void Navigate(object sender, CoreWebView2NavigationStartingEventArgs args)
    {
        if (IsLocal(args.Uri))
            return;
        args.Cancel = true;
        if (args.IsUserInitiated && !args.IsRedirected)
            OpenInBrowser(args.Uri);
    }

    private void NewWindow(object sender, CoreWebView2NewWindowRequestedEventArgs args)
    {
        args.Handled = true;
        if (!args.IsUserInitiated)
            return;
        if (IsLocal(args.Uri))
            view.CoreWebView2.Navigate(args.Uri);
        else
            OpenInBrowser(args.Uri);
    }

    private static void OpenInBrowser(string address)
    {
        if (!Uri.TryCreate(address, UriKind.Absolute, out var uri) || !string.IsNullOrEmpty(uri.UserInfo)
            || (uri.Scheme != Uri.UriSchemeHttp && uri.Scheme != Uri.UriSchemeHttps))
            return;
        try { Process.Start(new ProcessStartInfo(uri.AbsoluteUri) { UseShellExecute = true })?.Dispose(); }
        catch (Win32Exception) { }
    }

    private void ReceiveMessage(object sender, CoreWebView2WebMessageReceivedEventArgs args)
    {
        if (!IsLocal(args.Source))
            return;

        Dictionary<string, object> payload;
        try { payload = serializer.Deserialize<Dictionary<string, object>>(args.WebMessageAsJson); }
        catch (ArgumentException) { return; }
        catch (InvalidOperationException) { return; }

        var channel = ReadString(payload, "channel");
        if (channel == DesktopUpdates.Channel)
        {
            if (new Uri(args.Source).AbsolutePath == localPage.AbsolutePath)
                ReceiveUpdateMessage(payload);
            return;
        }
        if (channel == SaveChannel)
        {
            ReceiveSaveMessage(payload, args);
            return;
        }
        if (channel != Channel)
            return;
        switch (ReadString(payload, "action"))
        {
            case "get":
                SendState();
                break;
            case "apply":
                UpdatePreferences(new WindowPreferences
                {
                    Mode = ReadString(payload, "mode"),
                    Resolution = ReadString(payload, "resolution"),
                    Aspect = ReadString(payload, "aspect"),
                    ReturnMode = preferences.Mode == "fullscreen" ? preferences.ReturnMode : preferences.Mode
                });
                break;
            case "toggle-fullscreen":
                ToggleFullscreen();
                break;
            case "exit-fullscreen":
                if (preferences.Mode == "fullscreen") ToggleFullscreen();
                break;
        }
    }

    private static string ReadString(Dictionary<string, object> message, string property) =>
        message != null && message.TryGetValue(property, out var value) ? value as string : null;

    private async void ReceiveUpdateMessage(Dictionary<string, object> payload)
    {
        switch (ReadString(payload, "action"))
        {
            case "get":
                SendUpdateState();
                break;
            case "check":
                await updates.CheckAsync(lifetime.Token);
                break;
            case "save":
                await updates.ChangeRepositoryAsync(ReadString(payload, "repository"), lifetime.Token);
                break;
            case "reset":
                await updates.ChangeRepositoryAsync(DesktopUpdates.DefaultRepository, lifetime.Token);
                break;
            case "install":
                var installer = await updates.PrepareInstallerAsync(lifetime.Token);
                if (closing || installer == null) return;
                PendingUpdate = installer;
                Close();
                break;
        }
    }

    private void SendUpdateState()
    {
        if (closing) return;
        var core = view.CoreWebView2;
        if (core == null || !IsLocal(core.Source)) return;
        try { core.PostWebMessageAsJson(serializer.Serialize(updates.State)); }
        catch (InvalidOperationException) { }
    }

    private void ReceiveSaveMessage(Dictionary<string, object> payload, CoreWebView2WebMessageReceivedEventArgs args)
    {
        var requestId = ReadString(payload, "requestId");
        if (requestId?.Length > 128)
            return;
        var path = ReadString(payload, "path");
        switch (ReadString(payload, "action"))
        {
            case "browse":
                // Native dialogs start after WebView2 has returned from the message callback.
                QueueUi(() => SelectPath(requestId, "selection", () => BrowseSave(path)));
                break;
            case "browse-folder":
                QueueUi(() => SelectPath(requestId, "selection", () => BrowseFolder(path, "Escolha a pasta que contém savegame.dat.")));
                break;
            case "browse-game-folder":
                QueueUi(() => SelectPath(requestId, "selection", () => BrowseFolder(path, "Escolha a pasta do Link Evolution que contém YGO_2020.dat e YGO_2020.toc.")));
                break;
            case "drop":
                AcceptDroppedSave(args, requestId);
                break;
            case "steam":
                QueueUi(() => SelectPath(requestId, "steam", () => SteamShortcut.Open(this, path)));
                break;
            case "reload-catalog":
                QueueUi(() => ReloadCatalog(preservePage: false));
                break;
            case "reload-discovered-catalog":
                QueueUi(() => ReloadCatalog(preservePage: true));
                break;
        }
    }

    private string BrowseSave(string currentPath)
    {
        var directory = SaveFolder(currentPath);
        using var dialog = new OpenFileDialog
        {
            Title = "Escolher save do Link Evolution",
            Filter = "Arquivo de save (*.dat)|*.dat",
            InitialDirectory = directory,
            CheckFileExists = true,
            CheckPathExists = true,
            Multiselect = false,
            RestoreDirectory = true
        };
        return dialog.ShowDialog(this) == DialogResult.OK ? dialog.FileName : null;
    }

    private string BrowseFolder(string currentPath, string description)
    {
        using var dialog = new FolderBrowserDialog
        {
            Description = description,
            SelectedPath = SaveFolder(currentPath),
            ShowNewFolderButton = false
        };
        return dialog.ShowDialog(this) == DialogResult.OK ? dialog.SelectedPath : null;
    }

    private static string SaveFolder(string path)
    {
        try
        {
            if (string.IsNullOrWhiteSpace(path) || !Path.IsPathRooted(path))
                return "";
            var directory = Directory.Exists(path) ? path : Path.GetDirectoryName(path);
            return Directory.Exists(directory) ? directory : "";
        }
        catch (ArgumentException) { return ""; }
        catch (IOException) { return ""; }
        catch (NotSupportedException) { return ""; }
    }

    private void SelectPath(string requestId, string type, Func<string> pick)
    {
        if (choosingPath || restartingServer)
        {
            SendSaveMessage(requestId, type, error: "Conclua a operação em andamento.");
            return;
        }

        choosingPath = true;
        try { SendSaveMessage(requestId, type, pick()); }
        catch (InvalidOperationException error) { SendSaveMessage(requestId, type, error: error.Message); }
        catch (Exception error) when (error is IOException || error is UnauthorizedAccessException || error is ExternalException)
        {
            SendSaveMessage(requestId, type, error: "Não foi possível abrir o seletor de arquivos.");
        }
        finally { choosingPath = false; }
    }

    private void AcceptDroppedSave(CoreWebView2WebMessageReceivedEventArgs args, string requestId)
    {
        try
        {
            var objects = args.AdditionalObjects;
            var path = objects?.Count == 1 && objects[0] is CoreWebView2File file ? file.Path : null;
            if (!string.IsNullOrEmpty(path) && Path.IsPathRooted(path)
                && string.Equals(Path.GetExtension(path), ".dat", StringComparison.OrdinalIgnoreCase) && File.Exists(path))
            {
                SendSaveMessage(requestId, "selection", path);
                return;
            }
            SendSaveMessage(requestId, "selection", error: "Arraste um único arquivo de save .dat do Explorador.");
        }
        catch (Exception error) when (error is COMException || error is NotImplementedException || error is ArgumentException)
        {
            SendSaveMessage(requestId, "selection", error: "Não foi possível localizar o arquivo arrastado. Use o seletor de arquivos.");
        }
    }

    private void SendSaveMessage(string requestId, string type, string path = null, string error = null)
    {
        var core = view.CoreWebView2;
        if (closing || core == null || !IsLocal(core.Source))
            return;
        var response = new Dictionary<string, object>
        {
            ["channel"] = SaveChannel,
            ["type"] = type,
            ["path"] = path,
            ["requestId"] = requestId
        };
        if (error != null)
            response["error"] = error;
        core.PostWebMessageAsJson(serializer.Serialize(response));
    }

    private async void ReloadCatalog(bool preservePage)
    {
        if (restartingServer || choosingPath || server == null || loading.Visible || !IsLocal(view.CoreWebView2?.Source))
            return;
        var fragment = preservePage ? new Uri(view.CoreWebView2.Source).Fragment.TrimStart('#') : "settings";
        restartingServer = true;
        loading.Text = "Atualizando catálogo…";
        loading.Visible = true;
        view.Visible = false;
        loading.BringToFront();
        var previous = server;
        server = null;

        try
        {
            await Task.Run(previous.Dispose);
            if (closing)
                return;
            server = CreateServer();
            var port = await server.StartAsync(lifetime.Token);
            if (closing)
                return;
            localPage = new Uri("http://127.0.0.1:" + port + "/");
            var destination = new UriBuilder(localPage) { Query = "catalog=" + Guid.NewGuid().ToString("N"), Fragment = fragment };
            view.CoreWebView2.NavigationCompleted += RevealPage;
            view.CoreWebView2.Navigate(destination.Uri.AbsoluteUri);
        }
        catch (OperationCanceledException) when (closing) { }
        catch (Exception error)
        {
            if (!closing)
                Fail("Não foi possível atualizar o catálogo.\n\n" + error.Message);
        }
        finally { restartingServer = false; }
    }

    private void ToggleFullscreen() => UpdatePreferences(new WindowPreferences
    {
        Mode = preferences.Mode == "fullscreen" ? preferences.ReturnMode : "fullscreen",
        Resolution = preferences.Resolution,
        Aspect = preferences.Aspect,
        ReturnMode = preferences.Mode == "fullscreen" ? preferences.ReturnMode : preferences.Mode
    });

    protected override bool ProcessCmdKey(ref Message message, Keys keyData)
    {
        if (keyData == Keys.F11 || (keyData == Keys.Escape && preferences?.Mode == "fullscreen" && !view.ContainsFocus))
        {
            ToggleFullscreen();
            return true;
        }
        return base.ProcessCmdKey(ref message, keyData);
    }

    private void UpdatePreferences(WindowPreferences candidate)
    {
        if (!candidate.IsValid)
        {
            SendState("Selecione um modo de janela, resolução e proporção válidos.");
            return;
        }

        try { candidate.Save(preferencesFile, serializer); }
        catch (IOException)
        {
            SendState("Não foi possível salvar as configurações de janela.");
            return;
        }
        catch (UnauthorizedAccessException)
        {
            SendState("Não foi possível salvar as configurações de janela.");
            return;
        }

        preferences = candidate;
        ApplyPlacement(Screen.FromControl(this));
        SendState();
    }

    private void ApplyPlacement(Screen screen)
    {
        placing = true;
        try
        {
            monitor = screen.DeviceName;
            WindowState = FormWindowState.Normal;
            var fullscreen = preferences.Mode == "fullscreen";
            var windowed = preferences.Mode == "windowed";
            FormBorderStyle = windowed ? FormBorderStyle.Sizable : FormBorderStyle.None;
            MaximizeBox = windowed;
            MinimizeBox = windowed;
            if (fullscreen)
            {
                Bounds = screen.Bounds;
            }
            else
            {
                var work = screen.WorkingArea;
                if (windowed && preferences.Resolution == "auto")
                    work.Inflate(-work.Width / 20, -work.Height / 20);
                var chrome = SizeFromClientSize(Size.Empty);
                var available = new Size(Math.Max(1, work.Width - chrome.Width), Math.Max(1, work.Height - chrome.Height));
                var fitted = preferences.Fit(available);
                Bounds = Center(work, SizeFromClientSize(fitted));
            }
            ResizeWebView();
        }
        finally { placing = false; }
    }

    private void ResizeWebView()
    {
        var area = ClientRectangle;
        if (area.Width <= 0 || area.Height <= 0)
            return;
        view.Bounds = Center(area, preferences.Fit(area.Size));
    }

    private static Rectangle Center(Rectangle area, Size target) =>
        new Rectangle(area.X + (area.Width - target.Width) / 2, area.Y + (area.Height - target.Height) / 2,
            target.Width, target.Height);

    private void RefreshMonitor()
    {
        if (placing || closing || WindowState == FormWindowState.Minimized)
            return;
        var screen = Screen.FromControl(this);
        if (screen.DeviceName == monitor)
            return;
        monitor = screen.DeviceName;
        if (preferences.Mode != "windowed")
            ApplyPlacement(screen);
        SendState();
    }

    private void DisplaySettingsChanged(object sender, EventArgs args) => QueueUi(() =>
    {
        ApplyPlacement(Screen.FromControl(this));
        SendState();
    });

    private void SendState(string error = null)
    {
        var core = view.CoreWebView2;
        if (closing || core == null || !IsLocal(core.Source))
            return;
        var screen = Screen.FromControl(this).Bounds.Size;
        var state = new Dictionary<string, object>
        {
            ["channel"] = Channel,
            ["type"] = "state",
            ["mode"] = preferences.Mode,
            ["resolution"] = preferences.Resolution,
            ["aspect"] = preferences.Aspect,
            ["screen"] = new { width = screen.Width, height = screen.Height }
        };
        if (error != null)
            state["error"] = error;
        core.PostWebMessageAsJson(serializer.Serialize(state));
    }

    private void ActivateWindow()
    {
        if (WindowState == FormWindowState.Minimized)
            WindowState = FormWindowState.Normal;
        Activate();
        if (!SetForegroundWindow(Handle))
            FlashWindow(Handle, true);
    }

    private void QueueUi(Action action)
    {
        try
        {
            if (IsHandleCreated && !IsDisposed)
                BeginInvoke((MethodInvoker)(() => { if (!closing) action(); }));
        }
        catch (InvalidOperationException) { }
    }

    private void Fail(string message)
    {
        if (closing || failureShown)
            return;
        failureShown = true;
        MessageBox.Show(this, message, Text, MessageBoxButtons.OK, MessageBoxIcon.Error);
        Close();
    }

    protected override void OnFormClosed(FormClosedEventArgs args)
    {
        closing = true;
        lifetime.Cancel();
        updates.Changed -= SendUpdateState;
        activationRegistration?.Unregister(null);
        Microsoft.Win32.SystemEvents.DisplaySettingsChanged -= DisplaySettingsChanged;
        view.Dispose();
        server?.Dispose();
        lifetime.Dispose();
        base.OnFormClosed(args);
    }

    [DllImport("user32.dll")]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool SetForegroundWindow(IntPtr window);

    [DllImport("user32.dll")]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool FlashWindow(IntPtr window, [MarshalAs(UnmanagedType.Bool)] bool invert);
}

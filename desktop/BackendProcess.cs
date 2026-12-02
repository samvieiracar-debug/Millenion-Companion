using System;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.Win32.SafeHandles;

namespace MillenniumCompanion;

internal sealed class BackendProcess : IDisposable
{
    private readonly DesktopOptions options;
    private readonly TaskCompletionSource<int> ready = new TaskCompletionSource<int>(TaskCreationOptions.RunContinuationsAsynchronously);
    private readonly Job job = new Job();
    private Process process;
    private string lastError;
    private bool closing;

    public BackendProcess(DesktopOptions options)
    {
        this.options = options;
    }

    public event EventHandler Exited;

    public async Task<int> StartAsync(CancellationToken cancellation)
    {
        var directory = AppDomain.CurrentDomain.BaseDirectory;
        var executable = Path.Combine(directory, "MillenniumServer.exe");
        if (!File.Exists(executable))
            throw new InvalidOperationException("O servidor local do Millennium Companion não foi encontrado. Reinstale o aplicativo.");

        process = new Process
        {
            StartInfo = new ProcessStartInfo(executable, options.ServerArguments)
            {
                WorkingDirectory = directory,
                UseShellExecute = false,
                CreateNoWindow = true,
                RedirectStandardError = true,
                RedirectStandardOutput = true,
                RedirectStandardInput = true,
                StandardErrorEncoding = System.Text.Encoding.UTF8,
                StandardOutputEncoding = System.Text.Encoding.UTF8
            },
            EnableRaisingEvents = true
        };
        process.StartInfo.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";
        process.OutputDataReceived += ReadStatus;
        process.ErrorDataReceived += (_, message) =>
        {
            if (!string.IsNullOrWhiteSpace(message.Data))
                Volatile.Write(ref lastError, message.Data);
        };
        process.Exited += (_, __) =>
        {
            if (!ready.Task.IsCompleted)
                ready.TrySetResult(0);
            else if (!closing)
                Exited?.Invoke(this, EventArgs.Empty);
        };
        if (!process.Start())
            throw new InvalidOperationException("Não foi possível abrir o servidor local.");
        job.Attach(process);
        process.BeginOutputReadLine();
        process.BeginErrorReadLine();

        var timeout = Task.Delay(TimeSpan.FromSeconds(60), cancellation);
        if (await Task.WhenAny(ready.Task, timeout) != ready.Task)
        {
            cancellation.ThrowIfCancellationRequested();
            throw new TimeoutException("O servidor local demorou para iniciar. Feche a janela e tente novamente.");
        }
        cancellation.ThrowIfCancellationRequested();
        var port = await ready.Task;
        if (port == 0 || process.HasExited)
        {
            var details = Volatile.Read(ref lastError);
            throw new InvalidOperationException("Não foi possível iniciar o servidor local. Verifique se outra versão do Companion ainda está aberta."
                + (string.IsNullOrEmpty(details) ? "" : "\n\n" + details));
        }
        return port;
    }

    private void ReadStatus(object sender, DataReceivedEventArgs message)
    {
        const string prefix = "MILLENNIUM_READY ";
        if (message.Data != null && message.Data.StartsWith(prefix, StringComparison.Ordinal)
            && int.TryParse(message.Data.Substring(prefix.Length), NumberStyles.None, CultureInfo.InvariantCulture, out int port)
            && port == options.Port)
            ready.TrySetResult(port);
    }

    public void Dispose()
    {
        closing = true;
        try
        {
            if (process != null && !process.HasExited)
            {
                // Closing the pipe asks the server to run its normal shutdown.
                try { process.StandardInput.Close(); }
                catch (IOException) { }
                if (!process.WaitForExit(5000))
                    process.Kill();
            }
        }
        catch (InvalidOperationException) { }
        catch (System.ComponentModel.Win32Exception) { }
        finally
        {
            job.Dispose();
            process?.Dispose();
        }
    }

    private sealed class Job : IDisposable
    {
        private readonly SafeFileHandle handle;

        public Job()
        {
            handle = CreateJobObject(IntPtr.Zero, null);
            if (handle.IsInvalid)
                return;
            var limits = new ExtendedLimit { Basic = new BasicLimit { Flags = 0x2000 } };
            if (!SetInformationJobObject(handle, 9, ref limits, (uint)Marshal.SizeOf<ExtendedLimit>()))
                handle.Dispose();
        }

        public void Attach(Process child)
        {
            if (!handle.IsInvalid && !handle.IsClosed)
                AssignProcessToJobObject(handle, child.Handle);
        }

        public void Dispose() => handle.Dispose();

        [StructLayout(LayoutKind.Sequential)]
        private struct BasicLimit
        {
            public long ProcessTime, JobTime;
            public uint Flags;
            public UIntPtr MinWorkingSet, MaxWorkingSet;
            public uint ActiveProcesses;
            public UIntPtr Affinity;
            public uint Priority, Scheduling;
        }

        [StructLayout(LayoutKind.Sequential)]
        private struct ExtendedLimit
        {
            public BasicLimit Basic;
            public ulong ReadOperations, WriteOperations, OtherOperations, ReadBytes, WriteBytes, OtherBytes;
            public UIntPtr ProcessMemory, JobMemory, PeakProcessMemory, PeakJobMemory;
        }

        [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
        private static extern SafeFileHandle CreateJobObject(IntPtr attributes, string name);
        [DllImport("kernel32.dll")]
        private static extern bool SetInformationJobObject(SafeFileHandle job, int informationClass, ref ExtendedLimit info, uint length);
        [DllImport("kernel32.dll")]
        private static extern bool AssignProcessToJobObject(SafeFileHandle job, IntPtr process);
    }
}

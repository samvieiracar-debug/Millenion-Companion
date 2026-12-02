#define WIN32_LEAN_AND_MEAN
#define UNICODE
#define _UNICODE
#include <windows.h>
#include <tlhelp32.h>
#include <msi.h>
#include <msiquery.h>
#include <strsafe.h>

#define PATH_CAPACITY 32768

static UINT stop_update(MSIHANDLE install, const WCHAR *message, const WCHAR *path)
{
    MSIHANDLE record = MsiCreateRecord(2);
    if (record) {
        MsiRecordSetStringW(record, 0, L"[1] [2]");
        MsiRecordSetStringW(record, 1, message);
        MsiRecordSetStringW(record, 2, path);
        MsiProcessMessage(install, INSTALLMESSAGE_ERROR, record);
        MsiCloseHandle(record);
    }
    return ERROR_INSTALL_FAILURE;
}

static BOOL same_path(const WCHAR *first, const WCHAR *second)
{
    return CompareStringOrdinal(first, -1, second, -1, TRUE) == CSTR_EQUAL;
}

static BOOL absolute_directory(const WCHAR *input, WCHAR path[PATH_CAPACITY])
{
    size_t length = wcslen(input);
    BOOL drive = length >= 3 && input[1] == L':' && input[2] == L'\\';
    BOOL unc = length >= 5 && input[0] == L'\\' && input[1] == L'\\' &&
               input[2] != L'?' && input[2] != L'.';
    if (!drive && !unc) {
        return FALSE;
    }
    DWORD count = GetFullPathNameW(input, PATH_CAPACITY, path, NULL);
    if (!count || count > PATH_CAPACITY - 2) {
        return FALSE;
    }
    if (path[count - 1] != L'\\') {
        path[count++] = L'\\';
        path[count] = L'\0';
    }
    return TRUE;
}

__declspec(dllexport) UINT __stdcall ResolveCompanionUpdate(MSIHANDLE install)
{
    WCHAR product[39] = {0};
    DWORD product_size = ARRAYSIZE(product);
    UINT status = MsiGetPropertyW(install, L"WIX_UPGRADE_DETECTED", product, &product_size);
    BOOL upgrading = status != ERROR_SUCCESS || product_size != 0;
    if (!upgrading) {
        product_size = ARRAYSIZE(product);
        status = MsiGetPropertyW(install, L"ProductCode", product, &product_size);
    }
    if (status != ERROR_SUCCESS || product_size != 38) {
        return stop_update(install, L"Há instalações do Millennium Companion com destinos conflitantes.", L"");
    }

    MSIINSTALLCONTEXT context = MSIINSTALLCONTEXT_USERUNMANAGED;
    WCHAR state[8] = {0};
    DWORD size = ARRAYSIZE(state);
    status = MsiGetProductInfoExW(product, NULL, context, INSTALLPROPERTY_PRODUCTSTATE, state, &size);
    if (status == ERROR_UNKNOWN_PRODUCT) {
        context = MSIINSTALLCONTEXT_USERMANAGED;
        size = ARRAYSIZE(state);
        status = MsiGetProductInfoExW(product, NULL, context, INSTALLPROPERTY_PRODUCTSTATE, state, &size);
    }
    if (status != ERROR_SUCCESS || wcscmp(state, L"5") != 0) {
        return stop_update(install, L"Não foi possível confirmar a instalação anterior para este usuário.", L"");
    }

    WCHAR installed[PATH_CAPACITY] = {0};
    size = ARRAYSIZE(installed);
    status = MsiGetProductInfoExW(product, NULL, context, INSTALLPROPERTY_INSTALLLOCATION, installed, &size);
    if (status != ERROR_SUCCESS && status != ERROR_UNKNOWN_PROPERTY) {
        return stop_update(install, L"Não foi possível ler a pasta registrada pelo Windows Installer.", L"");
    }
    WCHAR registered[PATH_CAPACITY] = {0};
    size = ARRAYSIZE(registered);
    if (MsiGetPropertyW(install, L"COMPANION_REGISTERED_DIR", registered, &size) != ERROR_SUCCESS) {
        return stop_update(install, L"Não foi possível ler a pasta registrada pelo Companion.", L"");
    }

    WCHAR destination[PATH_CAPACITY];
    const WCHAR *selected = installed[0] ? installed : registered;
    if (!absolute_directory(selected, destination)) {
        return stop_update(install, L"A pasta da instalação anterior não pôde ser confirmada.", L"");
    }
    if (installed[0] && registered[0]) {
        WCHAR recorded[PATH_CAPACITY];
        if (!absolute_directory(registered, recorded) || !same_path(destination, recorded)) {
            return stop_update(install, L"Os registros da pasta instalada são conflitantes.", destination);
        }
    }
    DWORD attributes = GetFileAttributesW(destination);
    if (upgrading && (attributes == INVALID_FILE_ATTRIBUTES || !(attributes & FILE_ATTRIBUTE_DIRECTORY))) {
        return stop_update(install, L"A pasta da instalação anterior está indisponível. Conecte a unidade e tente novamente.", destination);
    }
    return MsiSetPropertyW(install, L"INSTALLFOLDER", destination);
}

static BOOL companion_in_use(const WCHAR *desktop, const WCHAR *server)
{
    HANDLE processes = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    if (processes == INVALID_HANDLE_VALUE) {
        return FALSE;
    }
    BOOL found = FALSE;
    PROCESSENTRY32W process = {0};
    process.dwSize = sizeof(process);
    for (BOOL next = Process32FirstW(processes, &process); next; next = Process32NextW(processes, &process)) {
        const WCHAR *executable;
        if (same_path(process.szExeFile, L"MillenniumCompanion.exe")) {
            executable = desktop;
        } else if (same_path(process.szExeFile, L"MillenniumServer.exe")) {
            executable = server;
        } else {
            continue;
        }
        HANDLE handle = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, process.th32ProcessID);
        if (handle == NULL) {
            continue;
        }
        WCHAR path[PATH_CAPACITY];
        DWORD length = ARRAYSIZE(path);
        found = QueryFullProcessImageNameW(handle, 0, path, &length) && same_path(path, executable);
        CloseHandle(handle);
        if (found) {
            break;
        }
    }
    CloseHandle(processes);
    return found;
}

__declspec(dllexport) UINT __stdcall CheckCompanionUpdate(MSIHANDLE install)
{
    WCHAR executable[PATH_CAPACITY];
    DWORD length = ARRAYSIZE(executable);
    if (MsiGetTargetPathW(install, L"INSTALLFOLDER", executable, &length) != ERROR_SUCCESS) {
        return stop_update(install, L"Não foi possível confirmar a pasta da atualização.", L"");
    }
    DWORD attributes = GetFileAttributesW(executable);
    if (attributes == INVALID_FILE_ATTRIBUTES || !(attributes & FILE_ATTRIBUTE_DIRECTORY)) {
        return stop_update(install, L"A pasta da instalação anterior está indisponível.", executable);
    }
    WCHAR server[PATH_CAPACITY];
    if (FAILED(StringCchCopyW(server, ARRAYSIZE(server), executable)) ||
        FAILED(StringCchCatW(server, ARRAYSIZE(server), L"MillenniumServer.exe")) ||
        FAILED(StringCchCatW(executable, ARRAYSIZE(executable), L"MillenniumCompanion.exe"))) {
        return stop_update(install, L"O caminho do Millennium Companion é longo demais.", L"");
    }
    if (companion_in_use(executable, server)) {
        return stop_update(install, L"Feche o Millennium Companion antes de atualizar. Você pode manter o jogo aberto.", L"");
    }
    return ERROR_SUCCESS;
}

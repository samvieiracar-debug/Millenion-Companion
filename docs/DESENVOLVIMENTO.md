# Guia técnico do Millennium Companion

[Voltar ao README](../README.md) · [Consultar o guia de uso](GUIA.md)

## Rodar e testar pelo código

No Windows, execute [Iniciar.cmd](../Iniciar.cmd) para abrir a versão de desenvolvimento no navegador. O script usa Python 3.10 ou superior e prepara um ambiente virtual com as dependências de [requirements.txt](../requirements.txt).

A suíte automatizada é mantida localmente. Em uma cópia de desenvolvimento que inclua a suíte, instale as dependências de teste e execute a descoberta. O padrão inclui `tests_decks.py`.

```powershell
python -m pip install -r requirements.txt httpx
python -m unittest discover -p "*test*.py" -v
```

O servidor também pode ser iniciado diretamente. Substitua os caminhos de exemplo pelos da instalação e do save que deseja usar.

```powershell
python backend.py --save ".\demo\savegame.dat" --game-dir ".\demo\jogo" --db ".\demo\history.sqlite3" --no-browser
```

`--save`, `--game-dir` e `--db` também podem ser passados a `Iniciar.cmd` ou a `MillenniumCompanion.exe`. Na instalação, o banco padrão é `%LOCALAPPDATA%\MillenniumCompanion\history.sqlite3`. Pelo código, `backend.py` usa `data/history.sqlite3` por padrão. Prefira um banco separado em testes. A opção `--import-v1` importa histórico de uma base anterior quando indicada. [Ponto de entrada e argumentos](../backend.py) · [Janela do Windows](../desktop/Program.cs)

## Pontos de entrada

| Área | Onde está |
| --- | --- |
| Servidor e estado compartilhado | `create_app()` em [backend.py](../backend.py) configura API, monitoramento e interface. |
| Save e catálogo | `load_startup_catalog()` em [save_source.py](../save_source.py) resolve o catálogo inicial. `Catalog.load()` em [game_data.py](../game_data.py) carrega dados do jogo. `parse_save()` em [save_reader.py](../save_reader.py) lê e valida o save. |
| Interface | `dashboard()`, `deckView()` e `editorView()` em [static/app.js](../static/app.js) renderizam a Central, a estante e o montador. `campaignShowcase()` em [static/showcase.js](../static/showcase.js) monta as telas de campanha. Os gráficos usam Chart.js empacotado localmente. |
| Gravação de decks | `edit_game_slot()` em [decks.py](../decks.py) atende `PUT /api/save/slots/{slot}`. `slot_confirmation()` acompanha a confirmação da gravação. `export_save_copy()` prepara a cópia para exportar. |
| Compras e probabilidades | [booster_opening.py](../booster_opening.py), [booster_fifo.py](../booster_fifo.py), [acquisition_odds.py](../acquisition_odds.py) e [pack_routes.py](../pack_routes.py) concentram sorteio, fila, planejamento e rotas de pacotes. |
| Assistente de baralhos | [deck_ai.py](../deck_ai.py) mantém a conversa e valida as propostas. [deck_ai_providers.py](../deck_ai_providers.py) contém os adaptadores e o login com ChatGPT. [deck_ai_provider_routes.py](../deck_ai_provider_routes.py) expõe configuração e sessão apenas no host. |
| Tracker e logs | [duel_tracker.py](../duel_tracker.py) mantém o estado de `/api/duel-tracker/state`. `game_native` identifica a leitura do jogo. A visão registra `zones` e eventos `zone_change`. [program_logs.py](../program_logs.py) armazena os logs. |
| Atualizador | `CheckAsync()`, `SelectRelease()` e `PrepareInstallerAsync()` em [desktop/DesktopUpdates.cs](../desktop/DesktopUpdates.cs) cobrem consulta, escolha do pacote e preparo do MSI. [InstallerUpdate.c](../InstallerUpdate.c) e [Millennium.wxs](../Millennium.wxs) tratam a instalação existente. |

## Reconstruir e publicar

Para gerar o MSI x64, use o Developer PowerShell do Visual Studio para x64 com Windows SDK, .NET SDK 8, PyInstaller e WiX 6 disponíveis. O build restaura o SDK do WebView2 pelo NuGet.

```powershell
python -m pip install -r requirements.txt PyInstaller
wix extension add WixToolset.UI.wixext/6.0.2
wix extension add WixToolset.Util.wixext/6.0.2
.\Build.ps1
```

[Build.ps1](../Build.ps1) gera o MSI x64 e o arquivo `millennium-update.json` na pasta `dist`. A opção `-Destination` define outro destino. O arquivo JSON registra a tag, o tamanho e o SHA-256 do MSI gerado.

Anexe os dois arquivos à mesma release estável no GitHub. Use como tag o valor `InformationalVersion` do projeto desktop e confira o SHA-256 do MSI enviado antes de publicar. O canal oficial consulta `/releases/latest/download/millennium-update.json` e recorre à API do GitHub se o arquivo estiver indisponível. Repositórios personalizados usam a API. Confira o download público do JSON e do MSI após publicar.

O atualizador usa a versão numérica do MSI para decidir se há atualização e a tag para apresentar a versão pública. Por exemplo, `v9.11.5` é a versão pública do pacote `0.7.38`.

A versão pública da janela vem de `InformationalVersion` em [MillenniumCompanion.csproj](../desktop/MillenniumCompanion.csproj). O número do pacote é usado na compilação, no MSI e no controle de cache do servidor. A distribuição inclui o software e o material gráfico do Companion. Os dados de catálogo são lidos da instalação local do jogo.

## Modelo de sorteio e estimativas

A build Steam 4815132 (`YuGiOh.exe`, SHA-256 `66111c28a79a557f9bf0ac4cda78bb37f8bedcc44596cc6dca68c432bf6b21a1`) usa os pesos `[10, 10, 10, 1]` para 0, 1, 2 e 3 cópias no contador do save. Na rotina de loja (RVA `0x85BFC0`), o peso repete cada entrada na ordem do arquivo e os sorteios usam `rand() % N`, com sete comuns e uma rara. A tabela fica no RVA `0xA776D0` (offset físico `0xA76AD0`). Os dois pools partem da coleção que existia antes do booster. [Comunicado do desenvolvedor](https://steamcommunity.com/app/1150640/discussions/0/1871749460500586614/) · [Faixa de rand() no Microsoft CRT](https://learn.microsoft.com/en-us/cpp/c-runtime-library/reference/rand?view=msvc-170)

O planejamento combina tamanho e ordem dos pools da instalação, contador do save e cópias que faltam no editor. As chances assumem chamadas independentes ao gerador. Para vários boosters, o valor conservador congela os pesos atuais. A faixa exibida nos detalhes também considera que cartas concorrentes podem atingir três cópias entre aberturas. As aberturas do Companion usam seu próprio gerador aleatório.

## Referências

- [Lotd, leitura de dados do jogo](https://github.com/pixeltris/Lotd)
- [Documentação de formato do save](https://github.com/yamyi/Yu-Gi-Oh-LOTD-LE-Save-Editor/blob/master/Documentation/SaveFormat.md)
- [SteamKit, leitor de KeyValues](https://github.com/SteamRE/SteamKit/blob/master/SteamKit2/SteamKit2/Types/KeyValue.cs)

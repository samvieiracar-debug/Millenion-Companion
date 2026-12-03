# Guia do Millennium Companion

O Companion usa o save e os dados de **Yu-Gi-Oh! Legacy of the Duelist: Link Evolution** para apresentar o seu progresso. A janela do Windows hospeda o serviço local. O celular acessa essa mesma sessão após o pareamento.

[Voltar ao README](../README.md) · [Consultar o guia técnico](DESENVOLVIMENTO.md)

## Instalação e atualizações

### Instalar no Windows

1. Abra as [releases do Companion](https://github.com/samvieiracar-debug/Millenion-Companion/releases/latest). Em **Assets**, baixe o arquivo `MillenniumCompanion-…-x64.msi`.
2. Execute o MSI, escolha a pasta de instalação e marque **Criar um atalho na Área de Trabalho** se quiser.
3. Na última tela, **Abrir a pasta da instalação** permite ir direto à pasta ao clicar em **Concluir**.
4. Abra **Millennium Companion** pelo Menu Iniciar ou pelo atalho criado.

A janela usa o **Microsoft Edge WebView2 Runtime** e o **.NET Framework 4.8**. O MSI já inclui o servidor local e suas dependências.

### Atualizar ou remover

A janela consulta o GitHub ao abrir. Use **Configurações → Atualizações do Companion → Verificar agora** para consultar de novo. Quando houver uma versão disponível, **Baixar e atualizar** baixa e verifica o pacote. A janela fecha e o instalador abre para você confirmar. A mesma tela exibe a versão pública do app, como `v9.11.2`.

Para atualizar manualmente, feche a janela do Companion, execute o novo MSI e confira a pasta detectada antes de clicar em **Atualizar**. O instalador reaproveita a pasta e a escolha do atalho. O jogo pode continuar aberto.

Em **Avançado**, o campo de repositório aceita `dono/repositório` ou uma URL de repositório público do GitHub. **Restaurar padrão** volta à fonte oficial do Companion. Para remover o aplicativo, use **Desinstalar Millennium Companion** no Menu Iniciar ou na pasta instalada. O banco local com histórico, listas e baralhos é preservado.

## Conectar o save e o catálogo

1. Abra **Configurações → Fonte de dados**. Use **Buscar automaticamente** para procurar o save ou escolha o arquivo com o Explorador. Arrastar `savegame.dat` para a janela do Companion produz a mesma seleção manual.
2. Confira se o saldo em DP e a campanha da Central batem com o perfil desejado. O Companion monitora o arquivo selecionado, valida o formato e guarda essa preferência.
3. Em **Configurações → Catálogo do jogo**, verifique quantos boosters foram carregados. Use **Buscar catálogo** para tentar uma nova detecção. Se precisar indicar o local, use **Escolher pasta do jogo** e selecione a pasta que contém `YGO_2020.dat` e `YGO_2020.toc`.

A busca de save dá prioridade ao perfil detectado da Steam e também procura saves em outros locais. O catálogo é carregado separadamente. Ter o saldo e a campanha na Central confirma a leitura do save. Ter boosters, textos de cartas e retratos disponíveis depende também do catálogo do jogo. Os arquivos do jogo vêm da sua instalação.

## Central e preferências

- A **Central do duelista** reúne saldo, coleção, taxa de vitórias, dano médio, campanha e a vitrine rotativa dos boosters desbloqueados. **Rostos** abre o último oponente derrotado identificado pelo histórico.
- Em **Baralhos → Baralho na tela inicial**, escolha **Primeiro do jogo**, **Escolhido por você** ou **Último usado**. Use a ficha para marcar um deck como usado. Clique em **Abrir baralho** na Central para ver sua composição.
- Em **Configurações → Janela do Companion**, escolha **Janela**, **Sem bordas** ou **Tela cheia**. A resolução e a proporção automáticas seguem o monitor atual. A janela usa um perfil próprio para preferências e cache. O celular usa o navegador do aparelho.
- **Pular intro** dispensa a animação atual. As Configurações permitem desativar a introdução nas próximas aberturas.
- **Adicionar à biblioteca Steam** abre o seletor de jogos externos. Use **Procurar** na Steam para selecionar o executável indicado e confirmar. [Ajuda da Steam sobre jogos externos](https://help.steampowered.com/pt-br/faqs/view/4B8B-9697-2338-40EC)

## Coleção e boosters

**Coleção.** Pesquise por nome, efeito ou código. A busca também aparece nos editores e nas listas de boosters. Expanda os grupos em **Filtros avançados** conforme necessário. O tipo distingue monstros normais, de efeito, de ritual, Fusão, Sincro, Xyz, Link e Pêndulo. Combine-o com **Efeito do monstro** quando precisar. Use **Ordenar por** para ordenar por nome, estrelas, tipo, série ou pacote. Estrelas incluem Nível e Classe Xyz. As ordenações por série e pacote usam a primeira origem compatível com a busca.

**Ficha da carta.** Abra uma miniatura para consultar efeito, raridade, pacotes e cartas relacionadas. Use as setas da ficha ou do teclado para percorrer resultados. No celular, deslize sobre a imagem. A miniatura mostra a carta inteira e pode usar uma edição diferente da representada no jogo. O texto segue os idiomas disponíveis no catálogo da instalação. O emblema no canto superior esquerdo marca primeiras cópias confirmadas nas últimas 24 horas. O filtro **Recém-adquiridas** inclui também cópias extras desse período. [Fonte das imagens de cartas](https://ygoprodeck.com/api-guide/)

**Booster específico.** Abra uma embalagem da vitrine ou da lista de boosters para ver o personagem, o progresso, as cartas do pacote e as que faltam. A arte da embalagem acompanha a série do pacote. As estimativas de aquisição variam conforme quantidade, coleção atual e modelo de sorteio.

**Abrir pacotes.** Escolha uma abertura de **1**, **10** ou **Personalizado**. No personalizado, combine boosters desbloqueados em função do saldo disponível, confira o custo e confirme a compra. Arraste para rasgar a embalagem e acompanhe a revelação das cartas. O resultado lista as cartas por booster. **Simular abertura** oferece uma prévia que preserva o saldo e a coleção.

**Fila.** Para compras, o Companion exige loja e boosters desbloqueados. Cada pedido reserva os DP, pode revelar as cartas enquanto a gravação está pendente e aguarda sua vez. O saldo da sala considera as reservas. A fila reaparece quando você volta e conserva o recibo de cada pedido. Se houver mudança no perfil, no saldo ou no catálogo, confira o estado do pedido antes de confirmar outra compra.

## Montar e gravar baralhos

1. Abra **Baralhos** e escolha uma das estantes, **Do jogo** ou **Criados no Companion**. Use **Novo baralho** para começar ou importe um arquivo `.ydk`.
2. Você pode partir de uma carta-base ou começar pela busca. Na ficha da carta, leia os efeitos e abra as relacionadas. Use **Adicionar** ou arraste pela alça para a composição. Para devolver uma cópia, use o controle de remoção ou arraste da composição de volta para **Cartas disponíveis**. Em telas estreitas, alterne entre busca e composição pelas abas do editor.
3. Em **Restrições de cartas do jogo**, consulte **Proibidas**, **Limitadas** e **Semilimitadas**. A arte mostra o emblema de restrição no canto superior direito e a legenda informa o número de cópias permitido.
4. Em **Dono, avatar e slot**, escolha o retrato entre os personagens liberados na Galeria. O título é gravado no slot e o avatar acompanha a gravação quando também estiver liberado no jogo. O nome do dono é mostrado na estante e na ficha do Companion.
5. Ao editar um baralho da estante **Do jogo**, **Salvar** atualiza o slot de origem. Para enviar um baralho da estante do Companion, use **Gravar no jogo** e escolha o slot. Baralhos de personagens liberados podem ser copiados pela Galeria com **Copiar para slot do jogo**. Ao escolher um slot já ocupado para uma cópia, confira a confirmação de substituição.

Um baralho jogável usa 40 a 60 cartas na seção principal, até 15 no extra e até 15 na reserva, respeitando os limites de cópias e a disponibilidade na coleção. **Exportar cópia** gera um save separado. A comparação de baralhos mostra composição e chances de encontrar cartas na mão inicial.

**Planejar aquisição.** No editor, selecione uma carta faltante e um booster. Ajuste a quantidade para estimar a chance de encontrar pelo menos uma cópia e a chance de completar as cópias desejadas. Para planejar várias faltantes com um orçamento, use **Comparar boosters para o baralho inteiro**.

**Quando o jogo está aberto.** A gravação durante a execução foi implementada para a build Steam 4815132 nas telas de menu compatíveis, incluindo o menu principal e a seleção da campanha. Se houver um duelo em andamento ou o save ainda estiver sendo sincronizado, a operação pode aguardar. No caso de um baralho, o editor consulta a confirmação do slot sem repetir a escrita. Confira o estado antes de enviar outra gravação. O Companion cria backups em `save-backups`, junto ao banco local.

### Toth

1. Em **Configurações → Toth**, escolha o provedor, informe o modelo e conecte sua conta ou chave. **Ollama** usa um modelo já instalado no computador. Para **Entrar com ChatGPT**, prepare o login no Companion e conclua a autorização no navegador do sistema. A disponibilidade depende da elegibilidade da sua conta. A lista de modelos mostra cobrança, cota gratuita, uso pelo plano ou execução local conforme os dados disponíveis para cada provedor.
2. Abra **Toth** no menu lateral para consultar a coleção, as estatísticas e estratégias de jogo. Use **Abrir no editor** para visitar a estante e escolher um deck. No montador cada deck tem sua própria conversa. Na ficha da carta, use **Montar com Toth**. Escreva seu objetivo ou escolha uma pré-opção e ajuste o texto. Você pode pedir para melhorar a consistência mantendo o Guarda Celta e o Poder do Guardião.
3. Compare as cartas que entram e saem e escolha o que aplicar. O Companion verifica as cópias em posse, a lista de restrições e a composição resultante. A aplicação atualiza o **rascunho**. Use o fluxo de salvamento do montador para salvar o baralho.

A conversa geral fica separada das conversas de baralho no perfil do save. O montador retoma as decisões registradas para o deck selecionado. Você pode pedir ao Toth geral para consultar as decisões de um baralho salvo pelo nome. Se mudar de tela enquanto ele responde, a resposta fica na conversa em que você fez a pergunta. Para usar o Toth em tela cheia no celular, ative o acesso ao assistente nas configurações do PC e conecte o celular por **Dispositivos**. As chaves e a configuração do provedor ficam no PC. Em um provedor remoto, somente a pergunta, as decisões de montagem e os recortes necessários do catálogo e da coleção são enviados. [Entrar com ChatGPT](https://developers.openai.com/siwc/token-sharing-open-source)

## Campanha, galeria e partidas

### Campanha e galeria

- **Campanha** mostra as seis séries, os duelos, os retratos, os últimos DP registrados e o progresso em **História** e **Duelo reverso**. Na página da série, use **Importar quadro** para acrescentar e enquadrar uma imagem local. [Logotipos das séries](https://www.yugioh.com/shows)
- Na **Galeria**, a busca por carta encontra personagens com baralhos que a utilizam. Clique no nome de um baralho do resultado para abrir a ficha já com ele em destaque. O perfil completo fica disponível após derrotar o personagem pelo menos uma vez, conforme o progresso identificado. Ao voltar da ficha, a galeria mantém a busca, a série e a página.
- **Conquistas** traz categorias, filtros e data de desbloqueio quando disponível no cache da Steam. As 24 conquistas contam com textos em português para preencher dados ausentes nesse cache.

### Acompanhar um duelo offline

1. No PC, abra **Acompanhar duelo → Acompanhar pelo jogo** pela Central. A leitura da build Steam 4815132 acompanha os LP, o turno e o oponente em campanhas e desafios offline. O baralho é atribuído quando a seleção é reconhecida.
2. Use **Ler pela imagem da janela** para leitura por OCR. Durante uma leitura nativa ativa, **Ler campo pela janela** analisa o tabuleiro de um jogo em 16:9. Selecione a janela do jogo. **Parar leitura do campo** fecha a captura e preserva a leitura nativa dos LP e do turno.
3. O diário agrupa por turno as mudanças observadas. Ele inclui os nomes e posições identificados e permite anotar jogadas manualmente. Confirme o resultado no fim para salvar a partida. Use **Cancelar registro** para sair de um rascunho manual.

A leitura do campo cobre as zonas visíveis, inclusive as duas extras. Zonas e cartas ambíguas podem ficar em branco. A visão do campo é processada em memória.

### Estatísticas e histórico

- Em **Estatísticas**, acompanhe vitórias, modos, invocações e dano. O dano médio divide o dano acumulado pelo número de partidas registradas. Os contadores do save agrupam derrotas, empates e abandonos nas partidas sem vitória.
- Na aba **Baralhos** de Estatísticas, use os filtros por modo e versão do deck. O botão **Estatísticas do baralho**, na ficha do deck, leva direto ao recorte correspondente. Os números por deck vêm das partidas confirmadas no diário.
- Em **Histórico**, filtre as mudanças por categoria e evidência. Uma abertura provável aparece como inferência a partir das alterações do save. As aberturas registradas pelo Companion têm seu próprio recibo.
- Em **Histórico → Partidas**, abra um resultado confirmado e consulte anotações, linha do tempo e logs vinculados que ainda estejam disponíveis. Use **Definir baralho** para associar ou corrigir o deck. O diário é a forma disponível de rever o que foi registrado na partida.
- Em **Histórico → Logs**, filtre por nível, categoria, texto ou período. **Pausar** congela a visualização durante a leitura. O registro segue em segundo plano. O banco de logs retém até 20 mil entradas dos últimos 14 dias e agrupa leituras repetitivas por amostragem.

## Celular e rede local

1. No PC, abra **Dispositivos** e clique em **Ativar acesso**.
2. No celular conectado ao mesmo Wi-Fi, escaneie o QR Code ou abra o endereço copiado do painel. Se o Windows pedir acesso à rede, selecione a rede privada usada no pareamento.
3. Toque no escaravelho flutuante para abrir a navegação. Para compras de boosters pelo celular, ative no PC a permissão de gastar DP para a sessão pareada. A simulação também está disponível sem essa permissão.
4. **Desativar acesso** revoga o convite e encerra as conexões. Fechar o Companion também encerra a sessão local de pareamento.

## Dados locais

O aplicativo instalado grava o histórico, os registros e as preferências em `%LOCALAPPDATA%\MillenniumCompanion`. O banco de histórico é `history.sqlite3`. O histórico de leituras e os registros são separados por save. Para guardar uma cópia do histórico, copie a pasta com o Companion encerrado.

## Solução de problemas

| Sintoma | O que conferir |
| --- | --- |
| **Dados indisponíveis ou perfil errado** | Abra **Configurações → Fonte de dados** e selecione o `savegame.dat` de Link Evolution. Se o arquivo estiver incompleto ou com assinatura inválida, espere o jogo terminar a gravação e tente novamente. |
| **Saldo aparece, mas a lista de boosters está vazia** | Confira **Catálogo do jogo**. Use **Buscar catálogo** ou aponte para a pasta com `YGO_2020.dat` e `YGO_2020.toc`. Verifique também se a loja e os boosters foram desbloqueados no perfil. |
| **Abertura ou gravação de baralho pendente** | Veja o pedido na fila ou a confirmação do slot. Nas sessões compatíveis, o Companion retoma a operação quando o jogo permite a gravação. Confira o saldo, o slot e o estado do save antes de reenviar. |
| **A janela falha ao iniciar** | Confira a presença do WebView2 Runtime e do .NET Framework 4.8. Se a interface abrir, procure a entrada correspondente em **Histórico → Logs**. |
| **O celular perdeu acesso** | Confirme que os aparelhos estão na mesma rede e que a janela continua aberta. Gere um convite novo em **Dispositivos** se a sessão anterior terminou. |
| **O rastreador não detecta a partida** | Confirme que o duelo é de campanha ou desafio offline em uma sessão compatível. Use a leitura pela janela ou o registro manual para os dados disponíveis. |
| **A atualização não aparece** | Abra **Configurações → Atualizações do Companion → Verificar agora**. Confira a conexão e o repositório configurado. A [release estável mais recente](https://github.com/samvieiracar-debug/Millenion-Companion/releases/latest) também disponibiliza o MSI. |

# Millennium Companion

Um painel para **Yu-Gi-Oh! Legacy of the Duelist: Link Evolution** no Windows. Explore as cartas e os boosters da sua coleção, monte baralhos com a ajuda do **Toth** e acompanhe a campanha e os resultados do seu save. Você também pode acessar o painel pelo navegador do celular na mesma rede.

**[Baixar para Windows x64](https://github.com/samvieiracar-debug/Millenion-Companion/releases/latest)** · [Guia de uso](docs/GUIA.md) · [Guia técnico](docs/DESENVOLVIMENTO.md)

![Central do duelista com saldo em DP, taxa de vitórias, dano médio e o baralho Guardiões do Milênio em destaque](docs/imagens/central.webp)

## Primeiros passos

1. Na página de download, baixe o **MSI x64** da última release e execute o instalador.
2. Abra **Millennium Companion** pelo Menu Iniciar. Em **Configurações → Fonte de dados**, confira o save detectado. Você pode usar a busca automática, escolher o arquivo no Explorador ou arrastá-lo para a janela.
3. Confira **Catálogo do jogo** nas Configurações. Se estiver indisponível, indique a pasta que contém `YGO_2020.dat` e `YGO_2020.toc`.
4. Comece pela **Coleção**, pela **Campanha** ou por **Baralhos**. Para abrir no celular, ative o acesso em **Dispositivos** e escaneie o QR Code na mesma rede Wi-Fi.

## O que você encontra

| Área | O que dá para fazer |
| --- | --- |
| **Coleção e boosters** | Buscar por nome, efeito ou código, localizar as origens de uma carta e acompanhar quanto falta para completar cada pacote. |
| **Baralhos** | Editar o próprio slot do jogo, montar listas no Companion e planejar a aquisição das cópias que faltam. |
| **Toth** | Pedir sugestões com base na coleção, revisar a estratégia e aplicar mudanças selecionadas ao rascunho. |
| **Campanha e galeria** | Acompanhar o progresso normal e reverso e encontrar quais baralhos de personagens usam uma carta. |
| **Duelos e estatísticas** | Consultar vitórias, dano médio e resultados por baralho, além de registrar partidas offline no diário. |

## Toth, assistente de baralhos

Abra **Toth** no menu lateral para consultar o jogo, sua coleção e suas estatísticas. Para trabalhar em uma lista, escolha um baralho na estante e use o Toth do montador. Cada baralho tem uma conversa própria. Na ficha de uma carta, escolha **Montar com Toth** para usá-la como ponto de partida.

![Toth no menu lateral com consulta de Duel Points, resposta em tópicos e nota sobre o save de demonstração](docs/imagens/toth.webp)

1. Em **Configurações → Toth**, escolha um provedor e configure sua conta, chave ou modelo local. O Companion oferece **Entrar com ChatGPT**, OpenAI Platform, NVIDIA Build, Gemini, Claude e Ollama. Use a lista de modelos para conferir as opções disponíveis e os indicadores de cobrança.
2. Abra um baralho e mande um pedido como *“Sugira uma carta da minha coleção para proteger o Guarda Celta Retreinado.”* Para mudar a lista, peça uma proposta e selecione as trocas que quer levar ao editor.
3. Confira o resultado no rascunho. O Companion verifica as cópias disponíveis e as restrições do jogo. Para guardar as mudanças, use **Salvar** no montador.

O Toth responde em texto livre. Ele consulta cartas, regras e dados do Companion com ferramentas de leitura. Cada página consultada mantém os registros completos. Propostas de edição passam pela validação do Companion e são apresentadas para você escolher.

Abra **Ferramentas** ao lado do campo de mensagem para escolher o que o Toth pode consultar naquela conversa. A conversa geral e cada baralho guardam sua própria seleção. O modelo recebe somente as funções liberadas, como catálogo, coleção e progresso. O montador também oferece cálculo da mão inicial e propostas para revisar antes de aplicar.

As conversas ficam no Companion. O consultor geral guarda seu próprio histórico e o montador retoma as decisões do deck aberto. Em um provedor de nuvem, o Companion envia o pedido, o contexto recente e os registros consultados para aquela resposta. Para usar o Toth em tela cheia no celular, autorize os dispositivos pareados nas configurações do PC.

[Configuração e uso do Toth](docs/GUIA.md#toth) · [Parear o celular](docs/GUIA.md#celular-e-rede-local)

## Fluxo de uso

```mermaid
flowchart LR
    A["Instalar e abrir no Windows"] --> B["Conectar o save e validar o catálogo"]
    B --> C["Abrir a Central do duelista"]
    C --> D["Explorar coleção e boosters"]
    C --> E["Montar ou editar baralhos"]
    E --> H["Refinar o baralho com Toth"]
    C --> F["Consultar campanha e estatísticas"]
    C --> G["Parear o celular por QR Code ou link"]
```

## Telas do Companion

As capturas foram feitas na interface em execução com um perfil de demonstração e progresso fictício.

![Estante egípcia com nove estojos de baralho distribuídos em duas prateleiras](docs/imagens/estantes.webp)

![Coleção filtrada por Exodia com opções de busca e as cartas completas exibidas na grade](docs/imagens/colecao.webp)

![Campanhas das seis séries com barras distintas para história e duelo reverso](docs/imagens/campanha.webp)

## Ajuda

[Instalação e atualizações](docs/GUIA.md#instalação-e-atualizações) · [Pareamento pelo celular](docs/GUIA.md#celular-e-rede-local) · [Solução de problemas](docs/GUIA.md#solução-de-problemas)

# Tech Toolkit Hub - Arquitetura

## 1. Arquitetura completa do projeto

Foi escolhida uma arquitetura em camadas, com separacao clara entre interface, orquestracao, servicos, persistencia e catalogo:

- `UI`: componentes visuais, navegacao, layout e renderizacao.
- `Controllers`: coordenam a interacao entre UI e servicos.
- `Services`: regras de negocio, pesquisa, favoritos, deteccao e instalacao.
- `Repositories`: leitura e escrita de JSON.
- `Models`: entidades do dominio como ferramentas, metodos de instalacao e tarefas.
- `Core`: configuracao, paths, tema e event bus.

A comunicacao e feita por um `EventBus` interno. Isso evita acoplamento direto entre UI e tarefas em background, especialmente para logs, estados de instalacao e refresh da interface.

## 2. Estrutura de pastas

```text
Tech Toolkit Hub/
├─ app/
│  ├─ bootstrap.py
│  ├─ core/
│  ├─ controllers/
│  ├─ models/
│  ├─ repositories/
│  ├─ services/
│  │  └─ installers/
│  └─ ui/
│     ├─ layout/
│     ├─ pages/
│     └─ widgets/
├─ assets/
├─ data/
│  ├─ state/
│  └─ tools/
├─ docs/
├─ main.py
└─ requirements.txt
```

## 3. Divisao por modulos

### `app/core`

- `config.py`: configuracao central da app.
- `paths.py`: paths do projeto e pastas de dados.
- `events.py`: barramento de eventos thread-safe.
- `theme.py`: tokens visuais e identidade do modo escuro.

### `app/models`

- `enums.py`: estados de instalacao e tipos de metodo.
- `tool.py`: definicao de ferramenta e metodos de instalacao.
- `task.py`: estado de tarefas de instalacao.

### `app/repositories`

- `tools_repository.py`: le o catalogo JSON.
- `state_repository.py`: persiste favoritos e estado local.

### `app/services`

- `catalog_service.py`: carrega e normaliza o catalogo.
- `search_service.py`: filtra por categoria, pesquisa e favoritos.
- `favorites_service.py`: alterna e persiste favoritos.
- `log_service.py`: centraliza logs da app.
- `detection_service.py`: verifica ferramentas instaladas.
- `installation_service.py`: gere fila de instalacao em background.
- acoes complementares de pacote: abrir, atualizar e desinstalar.

### `app/services/installers`

- `base.py`: contrato dos providers de instalacao.
- `winget.py`: provider principal.
- `shell.py`: providers para Chocolatey, PowerShell, Batch e instaladores locais.
- `url`: fallback para abrir pagina oficial quando nao existe instalador direto.
- `registry.py`: resolve o provider certo para cada metodo.

### `app/controllers`

- `app_controller.py`: estado da aplicacao, navegacao, selecao, favoritos e instalacoes.

### `app/ui`

- `app.py`: janela principal.
- `layout/sidebar.py`: menu lateral.
- `layout/header.py`: topo com pesquisa e acoes.
- `pages/dashboard_page.py`: metricas e resumo.
- `pages/catalog_page.py`: grelha de ferramentas.
- `pages/tool_details_page.py`: pagina/painel de detalhes da ferramenta selecionada.
- `widgets/tool_card.py`: cartao de cada ferramenta.
- `widgets/stat_card.py`: metricas do dashboard.
- `widgets/progress_panel.py`: progresso de batch.
- `widgets/log_panel.py`: consola de logs.

## 4. Como cada modulo comunica

Fluxo principal:

1. A UI dispara uma acao do utilizador.
2. O `AppController` recebe a acao.
3. O controller chama os servicos necessarios.
4. Os servicos leem ou gravam estado via repositories.
5. Servicos de background publicam eventos no `EventBus`.
6. A UI consome eventos no thread principal e atualiza o ecran.

Isto permite:

- trocar a UI no futuro sem reescrever a logica;
- adicionar novos instaladores sem mexer nos widgets;
- manter o catalogo fora da interface;
- suportar novas funcionalidades com menor impacto.

## 5. Classes necessarias

Principais classes desta primeira iteracao:

- `AppConfig`
- `EventBus`
- `ToolDefinition`
- `InstallMethod`
- `InstallationTask`
- `ToolCatalogRepository`
- `UserStateRepository`
- `CatalogService`
- `SearchService`
- `FavoritesService`
- `LogService`
- `DetectionService`
- `InstallerProvider`
- `WingetInstallerProvider`
- `ChocolateyInstallerProvider`
- `PowerShellInstallerProvider`
- `BatchInstallerProvider`
- `LocalInstallerProvider`
- `InstallerRegistry`
- `InstallationService`
- `AppController`
- `TechToolkitHubApp`
- `SidebarNavigation`
- `HeaderBar`
- `DashboardPage`
- `CatalogPage`
- `ToolCard`
- `ToolDetailsPage`
- `ProgressPanel`
- `LogPanel`

## 6. Fluxo da aplicacao

### Arranque

1. `main.py` cria a app.
2. `bootstrap.py` monta dependencias.
3. O controller carrega o catalogo.
4. A UI renderiza dashboard e ferramentas.
5. A deteccao de instaladas corre em background.

### Pesquisa e navegacao

1. O utilizador escolhe categoria ou favoritos.
2. O controller recalcula o conjunto visivel.
3. A `CatalogPage` re-renderiza os cartoes.

### Instalacao

1. O utilizador seleciona uma ou varias ferramentas.
2. O controller envia a lista para `InstallationService`.
3. O servico resolve o provider correto.
4. O provider executa o comando.
5. Logs e estados sao publicados no `EventBus`.
6. A UI atualiza progresso, cartoes e logs.

## 7. Tecnologia grafica escolhida e justificacao

Foi escolhida `CustomTkinter`.

Motivos:

- permite uma UI moderna com menos codigo que Tkinter puro;
- facilita modo escuro consistente;
- e simples de distribuir em Windows;
- tem curva de manutencao leve para um projeto que vai crescer;
- encaixa bem numa arquitetura modular separada da logica.

### Porque nao PySide6 nesta fase

PySide6 tem vantagens fortes para UIs muito complexas, tabelas avancadas e componentes enterprise. No entanto, para a primeira versao do hub, `CustomTkinter` permite evoluir mais rapido com menos peso operacional.

### Decisao de escalabilidade

A logica foi isolada da interface. Se no futuro houver necessidade de migrar para PySide6, a maior parte de `models`, `services`, `repositories` e `controllers` pode ser reaproveitada.

## Implementacao por fases

### Fase 1

- scaffold do projeto
- dashboard
- menu lateral
- pesquisa
- cartoes de ferramentas
- favoritos
- logs
- fila inicial de instalacao via `winget`
- deteccao basica de instaladas

### Fase 2

- instalacao em paralelo controlada
- filas pausaveis
- detalhes por ferramenta
- estados visuais por ferramenta: nao instalado, instalado, atualizacao disponivel, em instalacao e erro
- acoes por pacote: abrir, atualizar e desinstalar
- atualizacoes
- historico
- configuracoes

### Fase 3

- perfis de tecnico
- export/import de catalogos
- plugins de providers
- automacoes por script

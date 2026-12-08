# Tech Toolkit Hub

> Aplicação desktop para Windows que junta, num só sítio, **126 ferramentas** de suporte técnico, redes, cibersegurança e desenvolvimento. Permite pesquisar, instalar, atualizar e remover cada uma com um clique.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![CustomTkinter](https://img.shields.io/badge/UI-CustomTkinter-1F6AA5)
![winget](https://img.shields.io/badge/winget-Windows_Package_Manager-0078D4?logo=windows&logoColor=white)
![PowerShell](https://img.shields.io/badge/PowerShell-5391FE?logo=powershell&logoColor=white)
![PyInstaller](https://img.shields.io/badge/build-PyInstaller-informational)

Projeto desenvolvido em contexto de estágio profissional para resolver um problema real das equipas de suporte técnico: preparar um posto de trabalho obrigava a procurar, descarregar e instalar dezenas de ferramentas à mão. O Tech Toolkit Hub automatiza esse processo a partir de um catálogo curado.

---

## Funcionalidades

- **Catálogo com 126 ferramentas** em 12 categorias: Rede, Cibersegurança, Monitorização, Administração Windows, Desenvolvimento, Cloud, Bases de Dados, Virtualização, Suporte Remoto, entre outras.
- **Instalação com um clique** ou **em lote**, com uma fila em background que não bloqueia a interface.
- **Deteção automática** das ferramentas já instaladas e de atualizações disponíveis.
- **Ações por pacote**: abrir, atualizar e desinstalar.
- **Pesquisa e filtros** por categoria, texto e favoritos.
- **Dashboard** com métricas, painel de progresso e consola de logs em tempo real.
- **Elevação UAC sob pedido**: a app abre sem privilégios de administrador e só os pede quando instala ou remove software.
- **Executável único** (`--onefile`) gerado com PyInstaller, com o catálogo e os ícones embutidos.

---

## Estratégia de instalação

Nem todo o software está publicado no `winget`, por isso o hub suporta vários *providers* de instalação:

| Método | Ferramentas | Como funciona |
| --- | --- | --- |
| **winget** | 121 | Gestor de pacotes oficial do Windows (download, verificação de assinatura, instalação e remoção) |
| **Script PowerShell próprio** | 3 (Maven, Prometheus, RustDesk) | Descarrega o ficheiro da fonte oficial, **valida o checksum SHA-256/SHA-512**, instala ou extrai e configura `PATH` e variáveis de ambiente |
| **Download assistido** | 2 (VMware Workstation Pro, PC Manager) | Abre a página oficial, porque o fornecedor exige login ou não tem link direto. Não são usados espelhos não oficiais, por segurança |

A análise completa destas decisões está em [`docs/dificuldades_instalacao_automatica.txt`](docs/dificuldades_instalacao_automatica.txt).

---

## Arquitetura

Arquitetura em camadas, com um **EventBus** interno thread-safe que separa a interface das tarefas em background:

```text
UI (CustomTkinter) ──▶ AppController ──▶ Services ──▶ Repositories (JSON)
        ▲                                   │
        └──────────── EventBus ◀────────────┘   (progresso, logs, estados)
                                            │
                                   InstallerRegistry
                     ┌──────────┬───────────┼────────────┬──────────┐
                   winget   PowerShell   Chocolatey    Batch      Local / URL
```

- **Models**: `ToolDefinition`, `InstallMethod`, `InstallationTask`
- **Services**: catálogo, pesquisa, favoritos, deteção, instalação e logs
- **Installers**: padrão *Strategy/Provider*, que permite acrescentar um novo método de instalação sem mexer na UI
- **UI**: páginas (dashboard, catálogo, detalhes), layout (sidebar, header) e widgets reutilizáveis

Mais detalhe em [`docs/architecture.md`](docs/architecture.md).

---

## Como executar

### Pré-requisitos

- Windows 10/11 com `winget` (App Installer)
- Python 3.11 ou superior

### Modo desenvolvimento

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python main.py
```

### Gerar o executável

```powershell
.venv\Scripts\pip install pyinstaller
.venv\Scripts\pyinstaller TechToolkitHub.spec
```

O executável fica em `dist/TechToolkitHub.exe`. Pede elevação UAC ao arrancar.

### Scripts auxiliares

```powershell
python scripts/smoke_check.py         # dry-run sem GUI: valida o catálogo e os providers
python scripts/verify_winget_ids.py   # confirma que os IDs winget do catálogo existem
```

---

## Estrutura do repositório

```text
app/
  controllers/     # orquestração entre UI e serviços
  core/            # configuração, paths, tema, EventBus
  models/          # entidades de domínio
  repositories/    # persistência JSON
  services/
    installers/    # providers: winget, PowerShell, Chocolatey, batch, local
    system/        # elevação UAC e launcher
  ui/              # janela, páginas, layout e widgets
assets/            # ícones das ferramentas
data/
  tools/catalog.json   # catálogo de ferramentas
  state/               # favoritos e estado local
docs/              # arquitetura e decisões técnicas
scripts/           # utilitários de verificação
main.py
TechToolkitHub.spec
```

### Adicionar uma ferramenta ao catálogo

Basta acrescentar uma entrada em `data/tools/catalog.json`:

```json
{
  "id": "wireshark",
  "name": "Wireshark",
  "category": "Rede",
  "publisher": "Wireshark Foundation",
  "description": "Analisador de protocolos de rede.",
  "winget_id": "WiresharkFoundation.Wireshark",
  "homepage": "https://www.wireshark.org/",
  "tags": ["rede", "pcap"]
}
```

---

## O que aprendi

- Desenhar uma aplicação desktop **modular e extensível** (camadas, EventBus, padrão Provider).
- Gerir **concorrência** numa GUI: trabalho em background sem bloquear o thread da interface.
- Automatizar instalações no Windows com **winget e PowerShell**, incluindo a **validação de integridade** por checksum.
- Lidar com **privilégios** (UAC) e empacotar a aplicação com **PyInstaller**.
- Tomar decisões de segurança práticas, como recusar fontes de download não oficiais.

from app.controllers.app_controller import AppController
from app.core.config import AppConfig
from app.core.events import EventBus
from app.repositories.state_repository import UserStateRepository
from app.repositories.tools_repository import ToolCatalogRepository
from app.services.catalog_service import CatalogService
from app.services.detection_service import DetectionService
from app.services.favorites_service import FavoritesService
from app.services.installation_service import InstallationService
from app.services.log_service import LogService
from app.services.search_service import SearchService
from app.services.installers.registry import InstallerRegistry
from app.ui.app import TechToolkitHubApp


# Monta todos os services/controller e devolve a janela principal pronta a usar (injecao de dependencias manual).
def build_app() -> TechToolkitHubApp:
    config = AppConfig()
    bus = EventBus()

    tools_repository = ToolCatalogRepository(config.catalog_path)
    state_repository = UserStateRepository(config.favorites_state_path)

    catalog_service = CatalogService(
        tools_repository=tools_repository,
        state_repository=state_repository,
        preferred_categories=config.preferred_categories,
    )
    search_service = SearchService()
    favorites_service = FavoritesService(state_repository=state_repository)
    log_service = LogService(event_bus=bus)
    detection_service = DetectionService(log_service=log_service)
    installer_registry = InstallerRegistry()
    installation_service = InstallationService(
        event_bus=bus,
        log_service=log_service,
        installer_registry=installer_registry,
        max_workers=config.max_parallel_installs,
    )

    controller = AppController(
        event_bus=bus,
        config=config,
        catalog_service=catalog_service,
        search_service=search_service,
        favorites_service=favorites_service,
        detection_service=detection_service,
        installation_service=installation_service,
        log_service=log_service,
    )

    return TechToolkitHubApp(config=config, event_bus=bus, controller=controller)

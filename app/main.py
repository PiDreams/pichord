from __future__ import annotations

import sys

from app.audio.engine import AudioEngine
from app.config import APP_NAME, ASSETS_DIR, ORG_NAME, VERSION, Paths
from app.context import AppContext
from app.input.keymap import KeyMap
from app.library import starters
from app.library.library import Library
from app.library.presets import PresetStore
from app.sharing.queue import UploadQueue
from app.storage.database import Database
from app.storage.settings import Settings
from app.system.diagnostics import collect, write_report
from app.system.logging_setup import configure_logging, get_logger
from app.ui.theme import stylesheet


def build_context() -> AppContext:
    paths = Paths.default()
    paths.ensure()
    logger = configure_logging(paths)
    logger.info("Starting %s %s", APP_NAME, VERSION)

    database = Database(paths.database)
    version = database.migrate()
    logger.info("Database schema at version %s", version)

    settings = Settings.load(paths.settings)
    engine = AudioEngine(master_volume=float(settings.get("master_volume")))
    engine.configure_synth(settings.get("synth"))
    engine.configure_effects(
        settings.get("effects"),
        settings.get("effect_order"),
        str(settings.get("effect_filter")),
        float(settings.get("effect_cutoff")),
    )
    if engine.start():
        logger.info("Audio output ready at %s Hz on %s", engine.sample_rate, engine.device_name)
    else:
        logger.warning("Audio output unavailable: %s", engine.last_error)

    library = Library(paths, database)
    keymap = KeyMap(database)
    queue = UploadQueue(database)
    presets = PresetStore(database)
    seeded = presets.seed()
    if seeded:
        logger.info("Installed %s factory presets", seeded)
    recovered = queue.recover_interrupted()
    if recovered:
        logger.info("Recovered %s interrupted uploads", recovered)

    context = AppContext(
        paths=paths,
        settings=settings,
        library=library,
        engine=engine,
        keymap=keymap,
        queue=queue,
        presets=presets,
    )
    if settings.get("sharing_url"):
        context.configure_sharing(str(settings.get("sharing_url")), str(settings.get("sharing_token") or ""))
    if keymap.assigned_count() == 0 and not library.list():
        installed = starters.install(library, keymap)
        if installed:
            logger.info("Installed %s starter sounds", installed)
    return context


def run() -> int:
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication

    from app.ui.app_window import MainWindow
    from app.ui.boot import BootSplash

    context = build_context()
    logger = get_logger("main")
    application = QApplication(sys.argv)
    application.setApplicationName(APP_NAME)
    application.setOrganizationName(ORG_NAME)
    application.setApplicationVersion(VERSION)
    application.setStyleSheet(stylesheet(str(context.settings.get("theme"))))
    icon_path = ASSETS_DIR / "pichord-logo.svg"
    if icon_path.exists():
        application.setWindowIcon(QIcon(str(icon_path)))

    window = MainWindow(context)
    window.theme_changed.connect(lambda name: application.setStyleSheet(stylesheet(name)))

    if context.settings.get("boot_animation") and not context.settings.get("reduce_motion"):
        splash = BootSplash(False)
        splash.finished.connect(window.show)
        splash.start()
    else:
        window.show()

    if context.settings.get("sharing_enabled") and context.sync is not None:
        context.start_sync()

    try:
        code = application.exec()
    finally:
        context.settings.save()
        context.stop_sync()
        report = collect(context.paths, context.engine)
        write_report(context.paths, report)
        context.engine.close()
        logger.info("PiChord stopped")
    return code


def main() -> int:
    return run()


if __name__ == "__main__":
    raise SystemExit(main())

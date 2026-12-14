"""Telegram handler'lari."""


def register_handlers(dp) -> None:  # noqa: ANN001
    """Barcha routerlarni dispatcher'ga ulaydi (tartib muhim)."""
    from app.handlers import admin, feedback, history, registration, start, user_menu

    dp.include_router(start.router)
    dp.include_router(registration.router)
    dp.include_router(admin.router)
    dp.include_router(feedback.router)
    dp.include_router(history.router)
    dp.include_router(user_menu.router)

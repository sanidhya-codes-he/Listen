# press_keys: press one allowed key combination into the app named in when_app, if it is in front
from listen_agent.actions.apps import installed_app
from listen_agent.actions.keys import check_keys
from listen_agent.actions.registry import ActionError, primitive


@primitive("press_keys", params={"keys": str, "when_app": str})
def press_keys(system, keys, when_app):
    modifiers, key = check_keys(keys)
    # the owner (2026-12-06): keys go only where they were meant; Listen never switches apps
    if not system.in_front(installed_app(system, when_app)):
        raise ActionError("that app isn't in front, so no keys were pressed")
    system.press(modifiers, key)

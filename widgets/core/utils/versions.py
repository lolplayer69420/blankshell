"""Namespace version verification"""

import gi


def check_versions(namespace_list: list[tuple[str, str]]) -> None:
    """Check the required namepaces versions

    :param namespace_list: list[tuple[str]] - The required namespaces
    """
    for namespace in namespace_list:
        gi.require_version(namespace[0], namespace[1])


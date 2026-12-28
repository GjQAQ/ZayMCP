"""Command-line entry point for the server and installation checks."""

import importlib
import logging
from importlib.metadata import version

import click


@click.command('zaymcp', context_settings={'help_option_names': ['-h', '--help']})
@click.version_option(package_name='zaymcp', message='%(package)s %(version)s')
@click.option(
    '--check',
    'run_check',
    is_flag=True,
    help='Check dependencies, the OpticStudio installation and the Interactive Extension connection, then disconnect.',
)
def main(run_check: bool) -> None:
    """Run the ZayMCP server over stdio.

    \f
    :param bool run_check: Run the installation and connection checks and exit.
    """

    if run_check:
        check()
        return

    import zaymcp.server

    zaymcp.server.main()


def check() -> None:
    """
    Load the server and its dependencies, then read the connected window's version.

    :raises click.ClickException: A dependency or the OpticStudio connection failed.
    """

    click.echo(f'zaymcp {version("zaymcp")}')
    try:
        # Include dependencies loaded only during export or connection.
        for module in ('matplotlib.pyplot', 'scipy.io', 'pythonnet', 'zaymcp.server'):
            importlib.import_module(module)
        from zaymcp.zosapi.session import OpticStudioSession
    except Exception as exc:
        raise click.ClickException(
            f'Failed to load ZayMCP or its dependencies: {exc}'
        ) from exc

    click.echo('Python dependencies and MCP tools OK')
    logging.basicConfig(format='%(message)s')
    logging.getLogger('zaymcp.zosapi.session').setLevel(logging.INFO)
    try:
        with OpticStudioSession() as session:
            info = session.version()
    except Exception as exc:
        raise click.ClickException(f'OpticStudio check failed: {exc}') from exc

    click.echo(
        f'Connection OK (OpticStudio {info["zos_major_version"]}.{info["zos_minor_version"]}, '
        f'{info["mode"]}, license {info["license_status"]})'
    )
    click.echo(
        'Disconnected. If Interactive Extension closed, reopen it before starting your MCP host.'
    )

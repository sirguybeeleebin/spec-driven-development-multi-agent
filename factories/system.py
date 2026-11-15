from commands import SystemCheckCommand
from context import Context


def make_system_check_command(
    ctx: Context,
) -> tuple[SystemCheckCommand, dict]:
    return SystemCheckCommand(), ctx.args

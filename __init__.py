"""Native in-process Hermes plugin."""
import json

from .archive import Archive


def register(ctx):
    indexed = ctx.get_config('indexed', True)
    if type(indexed) is not bool:
        raise ValueError('scrollback: indexed must be a boolean')

    def owner(meta):
        from gateway.session_context import bound_session_env as bound, bound_session_key
        from hermes_constants import hermes_home_key

        if (ctx.in_delegated_child(include_subprocesses=True) or ctx.fork_origin()
                or bound('HERMES_CRON_SESSION') or meta.get('turn_origin')):
            return None
        session = bound('HERMES_SESSION_ID')
        if session != meta.get('session_id'):
            return None
        platform = bound('HERMES_SESSION_PLATFORM')
        source = bound('HERMES_SESSION_SOURCE')
        actor = bound('HERMES_SESSION_ACTOR_ID')
        if not platform and source in ('desktop', 'tui', 'cli', 'local') and not actor:
            actor = 'local-owner'
        parts = [hermes_home_key(), ctx.profile_name, bound_session_key(), platform or source,
                 actor, session, meta.get('task_id')]
        if all(isinstance(x, str) and x.strip() for x in parts):
            return json.dumps([platform, source, bound('HERMES_SESSION_PROFILE'), *parts])
        return None

    Archive(ctx, owner, indexed=indexed).register(ctx)

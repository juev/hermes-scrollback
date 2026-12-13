"""Offline A/B/C: a real Hermes dispatcher in one disposable home per arm."""
import json
import os
from pathlib import Path
import shutil
import sys
from typing import Any
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def probe(home, arm):
    if arm != 'A':
        target = home / 'plugins' / 'scrollback'
        target.mkdir(parents=True)
        for name in ('plugin.yaml', '__init__.py', 'archive.py'):
            shutil.copyfile(ROOT / name, target / name)
        config = {'plugins': {'enabled': ['scrollback'], 'entries': {
            'scrollback': {'settings': {'indexed': arm == 'C'}}}}}
        if '--bridge' not in sys.argv:
            config['tools'] = {'tool_search': {'enabled': 'off'}}
        (home / 'config.yaml').write_text(json.dumps(config))

    from hermes_constants import get_hermes_home
    assert get_hermes_home().resolve() == home
    from hermes_cli.plugins import discover_plugins
    from hermes_cli.middleware import apply_llm_request_middleware
    from gateway.session_context import set_session_vars
    from tools.calls import handle_function_call
    from tools.schemas import get_tool_definitions
    import tools.terminal_tool  # register the local executor

    discover_plugins()
    ids: dict[str, Any] = dict(session_id='session', task_id='task', conversation_id='root',
               turn_id='turn', api_request_id='turn:api:1')
    binding: dict[str, Any] = dict(session_key='route', session_id='session', platform='matrix',
                                   user_id='route-user', actor_id='alice')
    set_session_vars(**binding)
    definitions = get_tool_definitions(enabled_toolsets=['terminal', 'scrollback'], quiet_mode=True)
    names = {d['function']['name'] for d in definitions}
    assert 'terminal' in names, names
    bridge = '--bridge' in sys.argv
    if bridge:
        assert {'tool_search', 'tool_call'} <= names and 'output_read' not in names
        print('Deferred lookup through tool_call')
    request = {'tools': definitions}
    observed = apply_llm_request_middleware(request, **{k: v for k, v in ids.items() if k != 'conversation_id'})
    assert not observed.changed and observed.payload == request
    raw = handle_function_call('terminal', {'command': 'seq 1 3500'}, **ids)
    data = json.loads(raw)
    assert data['exit_code'] == 0 and data['error'] is None
    size = len(raw.encode())
    if arm == 'A':
        assert data['output'] == '\n'.join(map(str, range(1, 3501)))
        print('A original', size)
        return
    assert 'archive_id' in data, ('missing preview', list(data), names)
    if not bridge:
        assert 'output_read' in names and ('output_search' in names) == (arm == 'C')

    def lookup(name, arguments, **meta):
        if bridge:
            return handle_function_call('tool_call', {'calls': [{'name': name, 'arguments': arguments}]},
                                        enabled_toolsets=['terminal', 'scrollback'], **meta)
        return handle_function_call(name, arguments, **meta)

    args = dict(archive_id=data['archive_id'], start=1750, count=1)
    result = lookup('output_read', args, **ids)
    assert json.loads(result)['text'] == '1750\n'
    print(arm, 'preview', size, 'read', len(result.encode()), 'combined', size + len(result.encode()))
    if arm == 'C':
        query = dict(archive_id=data['archive_id'], query='1750')
        hits = lookup('output_search', query, **ids)
        assert json.loads(hits)['matches'] == [{'line': 1750, 'text': '1749\n1750\n1751\n'}]
        print('C search', len(hits.encode()), 'preview + search', size + len(hits.encode()))
    for key in ('session_id', 'task_id', 'conversation_id'):
        foreign = ids.copy()
        foreign[key] = 'other'
        denied = lookup('output_read', args, **foreign)
        assert json.loads(denied) == {'error': 'unavailable'}
    for key in ('session_key', 'actor_id', 'profile'):
        rebound = binding.copy()
        rebound[key] = 'other'
        set_session_vars(**rebound)
        assert json.loads(lookup('output_read', args, **ids)) == {'error': 'unavailable'}
    print(arm, 'six owner mismatches denied')
    from agent.delegation_context import delegated_child_context
    from agent.turn_facade import bind_detached_fork_origin
    set_session_vars(**binding)
    for context in (delegated_child_context('session'), bind_detached_fork_origin('side_question')):
        with context:
            assert json.loads(lookup('output_read', args, **ids)) == {'error': 'unavailable'}
    assert json.loads(lookup('output_read', args, **ids))['text'] == '1750\n'
    for override in ({'actor_id': ''}, {'cron_session': '1'}, {'actor_id': 'someone-else'}):
        other = binding.copy()
        other.update(override)
        set_session_vars(**other)
        result = handle_function_call('terminal', {'command': 'seq 1 3500'}, **ids)
        assert 'archive_id' not in json.loads(result), ('unexpected capture', list(override))
    print(arm, 'child, fork and changed or missing authority denied')


if __name__ == '__main__':
    arm = sys.argv[1]
    assert arm in ('A', 'B', 'C') and __debug__
    with tempfile.TemporaryDirectory() as directory:
        home = Path(directory).resolve()
        os.environ.update(HOME=str(home), HERMES_HOME=str(home), TERMINAL_ENV='local')
        os.chdir(home)
        probe(home, arm)

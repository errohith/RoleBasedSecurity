"""Admin-only CLI to show, revoke or restore a group membership (manual Exercise E demo).

This is the trusted ACL-management path: it uses the admin connection from .env, never the reader
role. Changing a membership touches one user_groups row; chunks and embeddings are not modified,
so the next search.py call reflects the change immediately.

  python membership.py show
  python membership.py revoke  --user meena --group SECURITY_ENGINEERING
  python search.py --user meena --question "What are recommended Kubernetes RBAC practices?"
  python membership.py restore --user meena --group SECURITY_ENGINEERING
  python membership.py reset          # back to data/users.json (same as re-running bootstrap.py)
"""
import argparse
import json
from common import connect, ROOT


def show(db):
    rows = db.execute("""SELECT u.user_id, coalesce(string_agg(ug.group_name, ', ' ORDER BY ug.group_name), '(none)')
                         FROM k8srag.users u LEFT JOIN k8srag.user_groups ug USING (user_id)
                         GROUP BY u.user_id ORDER BY u.user_id""").fetchall()
    for user, groups in rows:
        print(f'  {user:6} -> {groups}')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('action', choices=['show', 'revoke', 'restore', 'reset'])
    p.add_argument('--user')
    p.add_argument('--group')
    a = p.parse_args()
    if a.action in ('revoke', 'restore') and not (a.user and a.group):
        p.error('--user and --group are required for revoke/restore')

    with connect(admin=True, register=False) as db:
        if a.action == 'revoke':
            n = db.execute('DELETE FROM k8srag.user_groups WHERE user_id=%s AND group_name=%s',
                           (a.user, a.group)).rowcount
            print(f'REVOKED {a.user} - {a.group}' if n else f'{a.user} was not in {a.group} (no change)')
        elif a.action == 'restore':
            n = db.execute('INSERT INTO k8srag.user_groups(user_id, group_name) VALUES (%s,%s) '
                           'ON CONFLICT DO NOTHING', (a.user, a.group)).rowcount
            print(f'RESTORED {a.user} + {a.group}' if n else f'{a.user} already in {a.group} (no change)')
        elif a.action == 'reset':
            for u in json.loads((ROOT / 'data' / 'users.json').read_text()):
                db.execute('DELETE FROM k8srag.user_groups WHERE user_id=%s', (u['user_id'],))
                for g in u['groups']:
                    db.execute('INSERT INTO k8srag.user_groups VALUES (%s,%s)', (u['user_id'], g))
            print('Memberships reset to data/users.json')
        db.commit()
        n_chunks = db.execute('SELECT count(*) FROM k8srag.chunks').fetchone()[0]
        print('Current memberships:')
        show(db)
        print(f'(chunks stored: {n_chunks} — unchanged by membership edits)')


if __name__ == '__main__':
    main()

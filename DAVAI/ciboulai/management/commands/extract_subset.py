import os
import sqlite3
import subprocess
import sys
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = (
        'Build a fresh database containing only the N most recent experiments '
        'from an existing ciboulai database. The target database is created '
        'from scratch (full django migration history), then filled with the '
        'latest experiments, their task instances, notes and gmap references.'
    )

    def add_arguments(self, parser):
        parser.add_argument('source', help='path of the sqlite database to extract from')
        parser.add_argument(
            '--keep', type=int, default=1000, help='number of most recent experiments to keep (default: 1000)'
        )
        parser.add_argument(
            '--target',
            default='davaiprod.db.sqlite3',
            help='path of the database to create (default: davaiprod.db.sqlite3)',
        )
        parser.add_argument(
            '--force', action='store_true', help='overwrite the target database if it already exists'
        )

    def handle(self, *args, **options):
        source = Path(options['source'])
        target = Path(options['target'])
        keep = options['keep']

        if not source.is_file():
            raise CommandError(f'source database not found: {source}')
        if target.exists() and not options['force']:
            raise CommandError(f'target database already exists: {target} (use --force to overwrite)')
        if target.exists():
            target.unlink()

        target = target.resolve()
        source = source.resolve()

        self.stdout.write(f'creating fresh schema in {target}')
        env = dict(os.environ, DJANGO_DB=str(target))
        subprocess.run(
            [sys.executable, str(settings.BASE_DIR / 'manage.py'), 'migrate', '--noinput'],
            env=env,
            check=True,
        )

        self.stdout.write(f'extracting the {keep} most recent experiments from {source}')
        self._copy_data(source, target, keep)
        self.stdout.write(self.style.SUCCESS(f'done: fresh database in {target}'))

    def _copy_data(self, source, target, keep):
        db = sqlite3.connect(target)
        try:
            db.execute('ATTACH DATABASE ? AS prod', (str(source),))

            ids = [
                row[0]
                for row in db.execute('SELECT id FROM prod.main_ciboulexp ORDER BY id DESC LIMIT ?', (keep,))
            ]
            if not ids:
                raise CommandError('no experiment found in the source database')
            id_list = ','.join(str(i) for i in ids)

            # keep reference_id only when the referenced experiment is part of the subset
            copies = [
                (
                    'main_ciboulexp',
                    'INSERT INTO main_ciboulexp (id,user,xpid,json,xpinfo,summary,updated,reference_id,reference_path) '
                    'SELECT p.id,p.user,p.xpid,p.json,p.xpinfo,p.summary,p.updated,'
                    'CASE WHEN p.reference_id IN (%(ids)s) THEN p.reference_id ELSE NULL END,'
                    'p.reference_path '
                    'FROM prod.main_ciboulexp p WHERE p.id IN (%(ids)s)' % {'ids': id_list},
                ),
                ('main_task', 'INSERT INTO main_task (id,name) SELECT id,name FROM prod.main_task'),
                (
                    'main_taskinstance',
                    'INSERT INTO main_taskinstance (id,jsonTask,symbol,updated,expRef_id,taskRef_id) '
                    'SELECT p.id,p.jsonTask,p.symbol,p.updated,p.expRef_id,p.taskRef_id '
                    'FROM prod.main_taskinstance p WHERE p.expRef_id IN (%(ids)s)' % {'ids': id_list},
                ),
                (
                    'main_gmapreference',
                    'INSERT INTO main_gmapreference (id,mainCycle,ciboulexp_id) '
                    'SELECT id,mainCycle,ciboulexp_id FROM prod.main_gmapreference '
                    'WHERE ciboulexp_id IN (%(ids)s)' % {'ids': id_list},
                ),
                (
                    'main_note',
                    'INSERT INTO main_note (id,xpid,task,message) '
                    'SELECT id,xpid,task,message FROM prod.main_note '
                    'WHERE xpid IN (SELECT xpid FROM main_ciboulexp)',
                ),
            ]
            for table, statement in copies:
                before = db.total_changes
                db.execute(statement)
                self.stdout.write(f'  {table}: {db.total_changes - before}')
            self.stdout.write(
                f'  main_ciboulexp: kept {len(ids)} experiments (reference_id kept only within the subset)'
            )

            db.commit()
        finally:
            db.close()

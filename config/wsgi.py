"""
WSGI config for config project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/6.1/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_wsgi_application()
app = application

# On Vercel without an external database, initialize ephemeral /tmp SQLite on cold start.
if os.environ.get('VERCEL'):
    from django.conf import settings
    db_cfg = settings.DATABASES.get('default', {})
    if db_cfg.get('ENGINE') == 'django.db.backends.sqlite3':
        from pathlib import Path
        db_path = Path(db_cfg['NAME'])
        if not db_path.exists() or db_path.stat().st_size == 0:
            from django.core.management import call_command
            call_command('migrate', interactive=False, verbosity=0)
            call_command('load_demo_data', verbosity=0)

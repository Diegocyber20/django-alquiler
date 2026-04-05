import os
import shutil
from datetime import datetime
from django.core.management.base import BaseCommand
from django.conf import settings

class Command(BaseCommand):
    help = "Crea un backup de la base de datos SQLite (Reto #93)"

    def handle(self, *args, **options):
        # 1. Definir rutas
        db_path = settings.DATABASES['default']['NAME']
        backup_dir = os.path.join(settings.BASE_DIR, 'backups')
        
        if not os.path.exists(backup_dir):
            os.makedirs(backup_dir)

        # 2. Nombre del archivo con timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_name = f"backup_alquiler_{timestamp}.sqlite3"
        dest_path = os.path.join(backup_dir, backup_name)

        # 3. Copiar archivo
        try:
            shutil.copy2(db_path, dest_path)
            self.stdout.write(self.style.SUCCESS(f"Backup creado exitosamente: {backup_name}"))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error al crear backup: {e}"))

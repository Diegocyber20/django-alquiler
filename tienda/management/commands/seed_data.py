from django.core.management.base import BaseCommand
from tienda.models import Categoria, Pelicula, Cliente

class Command(BaseCommand):
    help = "Carga datos iniciales de prueba (Reto #91)"

    def handle(self, *args, **options):
        # 1. Crear Categoría
        cat, _ = Categoria.objects.get_or_create(nombre="Acción", defaults={"descripcion": "Películas de mucha adrenalina"})
        
        # 2. Crear Películas
        Pelicula.objects.get_or_create(
            titulo="Inception", anio=2010, categoria=cat, 
            defaults={"precio_alquiler": 12.00, "stock": 15, "director": "Christopher Nolan"}
        )
        Pelicula.objects.get_or_create(
            titulo="Mad Max", anio=2015, categoria=cat, 
            defaults={"precio_alquiler": 8.50, "stock": 10, "director": "George Miller"}
        )

        # 3. Crear Clientes
        Cliente.objects.get_or_create(
            nombre="Cliente de Prueba", dni="99999999", 
            defaults={"email": "prueba@test.com", "telefono": "987654321"}
        )

        self.stdout.write(self.style.SUCCESS("¡Datos iniciales cargados correctamente!"))

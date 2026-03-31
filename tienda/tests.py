from django.test import TestCase
from .models import Categoria, Pelicula, Cliente, Alquiler
from decimal import Decimal

class AlquilerTestCase(TestCase):
    def setUp(self):
        self.categoria = Categoria.objects.create(nombre="Acción")
        self.pelicula = Pelicula.objects.create(
            titulo="Mad Max",
            anio=2015,
            categoria=self.categoria,
            precio_alquiler=Decimal("12.50")
        )
        self.cliente = Cliente.objects.create(nombre="Juan Perez")

    def test_alquiler_asigna_precio_automaticamente(self):
        """Verifica que al crear un alquiler sin precio, se tome el de la película."""
        alquiler = Alquiler.objects.create(
            cliente=self.cliente,
            pelicula=self.pelicula
        )
        self.assertEqual(alquiler.precio, self.pelicula.precio_alquiler)

    def test_alquiler_conserva_precio_historico(self):
        """Verifica que si el precio de la película cambia, el alquiler viejo mantiene el suyo."""
        alquiler = Alquiler.objects.create(
            cliente=self.cliente,
            pelicula=self.pelicula
        )
        # Cambiamos precio de película
        self.pelicula.precio_alquiler = Decimal("20.00")
        self.pelicula.save()
        
        # El alquiler debe seguir teniendo 12.50
        alquiler.refresh_from_db()
        self.assertEqual(alquiler.precio, Decimal("12.50"))
